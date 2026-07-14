import json
import os

from django.conf import settings
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction, IntegrityError
from django.db.models import Q, Count
from django.http import HttpResponseForbidden, JsonResponse
from django.template.loader import render_to_string
from django.utils import timezone
from django.views import View

from accounts.models import Perfil
from attendance.models import Falta, Punicao
from core.models import ConfiguracaoOnibus, PontoEmbarque, Inscricao
from core.services import QueueService, TimeWindowEngine
from .forms import ConfigForm
from .models import AuditLog


class AdminRequiredMixin(LoginRequiredMixin):
    """Mixin que restringe acesso a usuários com role admin."""

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            perfil = getattr(request.user, 'perfil', None)
            if not perfil or perfil.role != 'admin':
                return HttpResponseForbidden(
                    render_to_string('403.html', request=request)
                )
        return super().dispatch(request, *args, **kwargs)


class AdminDashboardView(AdminRequiredMixin, View):
    """Dashboard administrativo com cards de navegação."""

    def get(self, request):
        pendentes_count = Perfil.objects.filter(
            status_analise='pendente'
        ).count()

        cards = [
            {
                'title': 'Cadastros Pendentes',
                'description': 'Aprovar ou reprovar cadastros de alunos',
                'url': 'admin_panel:pending_list',
                'icon': 'user-check',
                'badge': pendentes_count,
            },
            {
                'title': 'Configuração',
                'description': 'Configurações gerais do sistema',
                'url': 'admin_panel:config',
                'icon': 'settings',
            },
            {
                'title': 'Roles',
                'description': 'Gerenciar roles dos usuários',
                'url': 'admin_panel:roles',
                'icon': 'shield',
            },
            {
                'title': 'Rotas',
                'description': 'Gerenciar rotas de ônibus',
                'url': 'admin_panel:routes',
                'icon': 'map-pin',
            },
            {
                'title': 'Informes',
                'description': 'Criar e gerenciar informes',
                'url': 'admin_panel:informes',
                'icon': 'megaphone',
            },
            {
                'title': 'Reset Semestral',
                'description': 'Resetar dados ao início do semestre',
                'url': 'admin_panel:semester_reset',
                'icon': 'refresh-cw',
            },
        ]

        return render(request, 'admin_panel/dashboard.html', {
            'cards': cards,
            'pendentes_count': pendentes_count,
            'show_navbar': True,
            'active_tab': 'admin',
        })



class CadastrosListView(AdminRequiredMixin, View):
    """Lista perfis com filtro por status via abas HTMX + busca."""

    def get(self, request):
        status = request.GET.get('status', 'pendente')
        valid_statuses = ['pendente', 'aprovado', 'reprovado']
        if status not in valid_statuses:
            status = 'pendente'

        ordering = 'created_at' if status == 'pendente' else '-created_at'
        perfis = Perfil.objects.filter(status_analise=status).order_by(ordering)

        return render(request, 'admin_panel/cadastros.html', {
            'perfis': perfis,
            'status_atual': status,
            'show_navbar': True,
            'active_tab': 'admin',
        })


class CadastrosSearchFragment(AdminRequiredMixin, View):
    """Fragment HTMX para busca de cadastros."""

    def get(self, request):
        status = request.GET.get('status', 'pendente')
        query = request.GET.get('q', '').strip()

        valid_statuses = ['pendente', 'aprovado', 'reprovado']
        if status not in valid_statuses:
            status = 'pendente'

        ordering = 'created_at' if status == 'pendente' else '-created_at'
        perfis = Perfil.objects.filter(status_analise=status).order_by(ordering)

        if query:
            perfis = perfis.filter(
                Q(nome_completo__icontains=query) |
                Q(user__email__icontains=query)
            )

        return render(request, 'admin_panel/partials/cadastro_card.html', {
            'perfis': perfis,
            'status_atual': status,
        })


class CadastroDetailView(AdminRequiredMixin, View):
    """Detalhes do cadastro + links para documentos + botões aprovar/rejeitar."""

    def get(self, request, perfil_id):
        perfil = get_object_or_404(Perfil, pk=perfil_id)

        motivos_chips = [
            'Documento ilegível',
            'Documento cortado',
            'Comprovante desatualizado',
            'Dados inconsistentes',
        ]

        return render(request, 'admin_panel/cadastro_detail.html', {
            'perfil': perfil,
            'motivos_chips': motivos_chips,
            'show_navbar': True,
            'active_tab': 'admin',
        })


class AprovarCadastroView(AdminRequiredMixin, View):
    """POST: atualiza status para aprovado + AuditLog."""

    def post(self, request, perfil_id):
        perfil = get_object_or_404(Perfil, pk=perfil_id)

        with transaction.atomic():
            perfil.status_analise = 'aprovado'
            perfil.motivo_rejeicao = ''
            perfil.save(update_fields=['status_analise', 'motivo_rejeicao', 'updated_at'])

            AuditLog.objects.create(
                executor=request.user.perfil,
                acao=AuditLog.Acao.CADASTRO_APROVADO,
                descricao=f'Cadastro de {perfil.nome_completo} aprovado.',
                alvo_perfil=perfil,
            )

        return redirect('admin_panel:admin_cadastros')


class RejeitarCadastroView(AdminRequiredMixin, View):
    """POST: chips de motivo + texto livre, atualiza status=reprovado + motivo + AuditLog."""

    def post(self, request, perfil_id):
        perfil = get_object_or_404(Perfil, pk=perfil_id)

        # Coleta motivos dos chips selecionados + texto livre
        motivos_chips = request.POST.getlist('motivos')
        texto_livre = request.POST.get('motivo_texto', '').strip()

        partes = motivos_chips.copy()
        if texto_livre:
            partes.append(texto_livre)

        motivo_final = '; '.join(partes) if partes else 'Motivo não especificado'

        with transaction.atomic():
            perfil.status_analise = 'reprovado'
            perfil.motivo_rejeicao = motivo_final
            perfil.save(update_fields=['status_analise', 'motivo_rejeicao', 'updated_at'])

            AuditLog.objects.create(
                executor=request.user.perfil,
                acao=AuditLog.Acao.CADASTRO_REPROVADO,
                descricao=f'Cadastro de {perfil.nome_completo} reprovado. Motivo: {motivo_final}',
                alvo_perfil=perfil,
            )

        return redirect('admin_panel:admin_cadastros')


class RolesView(AdminRequiredMixin, View):
    """GET: lista alunos aprovados com papel atual + busca HTMX."""

    def get(self, request):
        perfis = Perfil.objects.filter(
            status_analise='aprovado'
        ).select_related('user').order_by('nome_completo')

        return render(request, 'admin_panel/roles.html', {
            'perfis': perfis,
            'show_navbar': True,
            'active_tab': 'admin',
        })


class RolesSearchFragment(AdminRequiredMixin, View):
    """Fragment HTMX para busca de roles."""

    def get(self, request):
        query = request.GET.get('q', '').strip()

        perfis = Perfil.objects.filter(
            status_analise='aprovado'
        ).select_related('user').order_by('nome_completo')

        if query:
            perfis = perfis.filter(
                Q(nome_completo__icontains=query) |
                Q(user__email__icontains=query)
            )

        return render(request, 'admin_panel/partials/roles_list.html', {
            'perfis': perfis,
        })


class AlterarRoleView(AdminRequiredMixin, View):
    """POST via HTMX: altera role, impede auto-revogação de admin, AuditLog."""

    def post(self, request, perfil_id):
        perfil = get_object_or_404(Perfil, pk=perfil_id)
        new_role = request.POST.get('role', '').strip()

        valid_roles = [choice[0] for choice in Perfil.Role.choices]
        if new_role not in valid_roles:
            return render(request, 'admin_panel/partials/role_row.html', {
                'perfil': perfil,
                'error': 'Role inválido.',
            }, status=422)

        # Impedir auto-revogação de admin
        if perfil.pk == request.user.perfil.pk and new_role != 'admin':
            return render(request, 'admin_panel/partials/role_row.html', {
                'perfil': perfil,
                'error': 'Você não pode revogar seu próprio acesso admin.',
            }, status=403)

        old_role = perfil.role

        if old_role == new_role:
            return render(request, 'admin_panel/partials/role_row.html', {
                'perfil': perfil,
            })

        with transaction.atomic():
            perfil.role = new_role
            perfil.save(update_fields=['role', 'updated_at'])

            AuditLog.objects.create(
                executor=request.user.perfil,
                acao=AuditLog.Acao.ROLE_ALTERADO,
                descricao=f'Role de {perfil.nome_completo} alterado: {old_role} → {new_role}',
                alvo_perfil=perfil,
            )

        return render(request, 'admin_panel/partials/role_row.html', {
            'perfil': perfil,
        })


class RotasView(AdminRequiredMixin, View):
    """GET: lista pontos de embarque IDA e VOLTA."""

    def get(self, request):
        pontos_ida = PontoEmbarque.objects.filter(trecho__in=['ida', 'ambos']).order_by('ordem', 'nome')
        pontos_volta = PontoEmbarque.objects.filter(trecho__in=['volta', 'ambos']).order_by('ordem', 'nome')
        return render(request, 'admin_panel/rotas.html', {
            'pontos_ida': pontos_ida,
            'pontos_volta': pontos_volta,
            'show_navbar': True,
            'active_tab': 'admin',
        })


class AdicionarPontoView(AdminRequiredMixin, View):
    """POST: cria novo ponto de embarque."""

    def post(self, request):
        nome = request.POST.get('nome', '').strip()
        trecho = request.POST.get('trecho', '').strip()
        if not nome or trecho not in ['ida', 'volta', 'ambos']:
            return redirect('admin_panel:admin_rotas')
        if PontoEmbarque.objects.filter(nome=nome, trecho=trecho).exists():
            return redirect('admin_panel:admin_rotas')
        PontoEmbarque.objects.create(nome=nome, trecho=trecho, ordem=PontoEmbarque.objects.count())
        AuditLog.objects.create(
            executor=request.user.perfil,
            acao=AuditLog.Acao.PONTO_CRIADO,
            descricao=f'Ponto "{nome}" ({trecho}) criado.',
        )
        return redirect('admin_panel:admin_rotas')


class EditarPontoView(AdminRequiredMixin, View):
    """POST: renomeia ponto de embarque."""

    def post(self, request, ponto_id):
        ponto = get_object_or_404(PontoEmbarque, pk=ponto_id)
        novo_nome = request.POST.get('nome', '').strip()
        if not novo_nome:
            return redirect('admin_panel:admin_rotas')
        old_nome = ponto.nome
        ponto.nome = novo_nome
        ponto.save(update_fields=['nome'])
        AuditLog.objects.create(
            executor=request.user.perfil,
            acao=AuditLog.Acao.PONTO_EDITADO,
            descricao=f'Ponto renomeado: "{old_nome}" → "{novo_nome}"',
        )
        return redirect('admin_panel:admin_rotas')


class DesativarPontoView(AdminRequiredMixin, View):
    """POST: desativa ponto de embarque."""

    def post(self, request, ponto_id):
        ponto = get_object_or_404(PontoEmbarque, pk=ponto_id)
        ponto.ativo = False
        ponto.save(update_fields=['ativo'])
        AuditLog.objects.create(
            executor=request.user.perfil,
            acao=AuditLog.Acao.PONTO_DESATIVADO,
            descricao=f'Ponto "{ponto.nome}" ({ponto.trecho}) desativado.',
        )
        return redirect('admin_panel:admin_rotas')


class ReativarPontoView(AdminRequiredMixin, View):
    """POST: reativa ponto de embarque."""

    def post(self, request, ponto_id):
        ponto = get_object_or_404(PontoEmbarque, pk=ponto_id)
        ponto.ativo = True
        ponto.save(update_fields=['ativo'])
        AuditLog.objects.create(
            executor=request.user.perfil,
            acao=AuditLog.Acao.PONTO_EDITADO,
            descricao=f'Ponto "{ponto.nome}" ({ponto.trecho}) reativado.',
        )
        return redirect('admin_panel:admin_rotas')


class DeletarPontoView(AdminRequiredMixin, View):
    """POST: deleta ponto de embarque permanentemente."""

    def post(self, request, ponto_id):
        ponto = get_object_or_404(PontoEmbarque, pk=ponto_id)
        nome = ponto.nome
        trecho = ponto.trecho
        ponto.delete()
        AuditLog.objects.create(
            executor=request.user.perfil,
            acao=AuditLog.Acao.PONTO_DESATIVADO,
            descricao=f'Ponto "{nome}" ({trecho}) apagado permanentemente.',
        )
        return redirect('admin_panel:admin_rotas')


class ReordenarPontosView(AdminRequiredMixin, View):
    """POST: reordena pontos de embarque via JSON body."""

    def post(self, request):
        try:
            order = json.loads(request.body)
            for idx, ponto_id in enumerate(order.get('order', [])):
                PontoEmbarque.objects.filter(pk=ponto_id).update(ordem=idx)
        except (json.JSONDecodeError, TypeError):
            pass
        return redirect('admin_panel:admin_rotas')


class ConfigView(AdminRequiredMixin, View):
    """GET: formulário pré-preenchido. POST: salva config + demote/promote se capacidade mudou."""

    def get(self, request):
        config = ConfiguracaoOnibus.load()
        if config:
            form = ConfigForm(instance=config)
        else:
            form = ConfigForm()

        return render(request, 'admin_panel/config.html', {
            'form': form,
            'show_navbar': True,
            'active_tab': 'admin',
        })

    def post(self, request):
        config = ConfiguracaoOnibus.load()
        old_capacidade = config.capacidade if config else None

        if config:
            form = ConfigForm(request.POST, instance=config)
        else:
            form = ConfigForm(request.POST)

        if not form.is_valid():
            return render(request, 'admin_panel/config.html', {
                'form': form,
                'show_navbar': True,
                'active_tab': 'admin',
            })

        with transaction.atomic():
            new_config = form.save(commit=False)
            new_config.pk = 1
            new_config.save()

            new_capacidade = new_config.capacidade

            if old_capacidade is not None and new_capacidade != old_capacidade:
                if new_capacidade < old_capacidade:
                    QueueService.demote_excess('ida')
                    QueueService.demote_excess('volta')
                else:
                    # Promote until full
                    for _ in range(new_capacidade - old_capacidade):
                        QueueService.promote_next('ida')
                        QueueService.promote_next('volta')

                AuditLog.objects.create(
                    executor=request.user.perfil,
                    acao=AuditLog.Acao.CONFIG_ALTERADA,
                    descricao=f'Capacidade alterada: {old_capacidade} → {new_capacidade}',
                )
            elif old_capacidade is None:
                AuditLog.objects.create(
                    executor=request.user.perfil,
                    acao=AuditLog.Acao.CONFIG_ALTERADA,
                    descricao=f'Configuração criada. Capacidade: {new_capacidade}',
                )

        messages.success(request, 'Configurações salvas com sucesso!')
        return redirect('admin_panel:admin_config')


class ResetSemestreView(AdminRequiredMixin, View):
    """GET: lista instituições com checkboxes + contagem de afetados.
    POST: executa reset semestral (deleta matrícula, limpa campo, seta status=incompleto).
    """

    def get(self, request):
        janela_aberta = TimeWindowEngine.is_open()

        # Agrupa instituições distintas de perfis aprovados com contagem
        instituicoes = (
            Perfil.objects.filter(status_analise='aprovado')
            .exclude(instituicao='')
            .values('instituicao')
            .annotate(total=Count('id'))
            .order_by('instituicao')
        )

        return render(request, 'admin_panel/reset_semestre.html', {
            'instituicoes': instituicoes,
            'janela_aberta': janela_aberta,
            'show_navbar': True,
            'active_tab': 'admin',
        })

    def post(self, request):
        # Validar que a janela não está aberta
        if TimeWindowEngine.is_open():
            messages.error(
                request,
                'Não é possível executar o reset enquanto a janela de inscrição está aberta.'
            )
            return redirect('admin_panel:admin_reset_semestre')

        instituicoes_selecionadas = request.POST.getlist('instituicoes')

        if not instituicoes_selecionadas:
            messages.error(request, 'Selecione pelo menos uma instituição.')
            return redirect('admin_panel:admin_reset_semestre')

        total_resetados = 0

        with transaction.atomic():
            perfis = Perfil.objects.filter(
                status_analise='aprovado',
                instituicao__in=instituicoes_selecionadas,
            )

            for perfil in perfis:
                # Deletar arquivo de matrícula do filesystem
                if perfil.matricula_url:
                    filepath = settings.UPLOAD_DIR / perfil.matricula_url
                    if os.path.isfile(filepath):
                        os.remove(filepath)

                # Limpar campo e setar status
                perfil.matricula_url = ''
                perfil.status_analise = 'incompleto'
                perfil.save(update_fields=['matricula_url', 'status_analise', 'updated_at'])
                total_resetados += 1

            # Registrar AuditLog
            AuditLog.objects.create(
                executor=request.user.perfil,
                acao=AuditLog.Acao.RESET_SEMESTRAL,
                descricao=(
                    f'Reset semestral executado. '
                    f'Instituições: {", ".join(instituicoes_selecionadas)}. '
                    f'Total de perfis resetados: {total_resetados}.'
                ),
            )

        messages.success(
            request,
            f'Reset semestral concluído. {total_resetados} perfil(is) resetado(s).'
        )
        return redirect('admin_panel:admin_reset_semestre')


class FaltasHistoricoView(AdminRequiredMixin, View):
    """GET: lista faltas e punições de um aluno específico."""

    def get(self, request, perfil_id):
        perfil = get_object_or_404(Perfil, pk=perfil_id)
        faltas = Falta.objects.filter(perfil=perfil).order_by('-created_at')
        punicoes = Punicao.objects.filter(perfil=perfil).order_by('-created_at')

        return render(request, 'admin_panel/faltas_historico.html', {
            'perfil': perfil,
            'faltas': faltas,
            'punicoes': punicoes,
            'show_navbar': True,
            'active_tab': 'admin',
        })


class RemoverFaltaView(AdminRequiredMixin, View):
    """POST: soft-delete de falta com motivo + AuditLog."""

    def post(self, request, falta_id):
        falta = get_object_or_404(Falta, pk=falta_id)
        motivo = request.POST.get('motivo_remocao', '').strip()

        with transaction.atomic():
            falta.removida = True
            falta.removida_por = request.user.perfil
            falta.motivo_remocao = motivo
            falta.save(update_fields=['removida', 'removida_por', 'motivo_remocao'])

            AuditLog.objects.create(
                executor=request.user.perfil,
                acao=AuditLog.Acao.FALTA_REMOVIDA,
                descricao=f'Falta de {falta.perfil.nome_completo} ({falta.trecho} - {falta.data_falta}) removida. Motivo: {motivo}',
                alvo_perfil=falta.perfil,
            )

        return redirect('admin_panel:admin_faltas', perfil_id=falta.perfil.pk)


class AdminInscricoesView(AdminRequiredMixin, View):
    """Lista alunos aprovados com status de inscrição + busca."""

    def get(self, request):
        query = request.GET.get('q', '').strip()

        perfis = Perfil.objects.filter(
            status_analise='aprovado'
        ).select_related('user').order_by('nome_completo')

        if query:
            perfis = perfis.filter(
                Q(nome_completo__icontains=query) |
                Q(user__email__icontains=query)
            )

        # Prefetch inscricoes for display
        perfis_with_inscricao = []
        for perfil in perfis:
            inscricao = Inscricao.objects.filter(perfil=perfil).first()
            perfis_with_inscricao.append({
                'perfil': perfil,
                'inscricao': inscricao,
            })

        return render(request, 'admin_panel/inscricoes.html', {
            'perfis_with_inscricao': perfis_with_inscricao,
            'query': query,
            'show_navbar': True,
            'active_tab': 'admin',
        })


class AdminEditarInscricaoView(AdminRequiredMixin, View):
    """GET: form para editar inscrição. POST: salva alterações usando QueueService."""

    def get(self, request, perfil_id):
        perfil = get_object_or_404(Perfil, pk=perfil_id, status_analise='aprovado')
        inscricao = Inscricao.objects.filter(perfil=perfil).first()

        pontos_ida = PontoEmbarque.ativos_ida()
        pontos_volta = PontoEmbarque.ativos_volta()

        return render(request, 'admin_panel/editar_inscricao.html', {
            'perfil': perfil,
            'inscricao': inscricao,
            'pontos_ida': pontos_ida,
            'pontos_volta': pontos_volta,
            'show_navbar': True,
            'active_tab': 'admin',
        })

    def post(self, request, perfil_id):
        perfil = get_object_or_404(Perfil, pk=perfil_id, status_analise='aprovado')
        inscricao = Inscricao.objects.filter(perfil=perfil).first()

        ponto_ida_id = request.POST.get('ponto_ida', '').strip()
        ponto_volta_id = request.POST.get('ponto_volta', '').strip()

        ponto_ida = PontoEmbarque.objects.filter(pk=ponto_ida_id).first() if ponto_ida_id else None
        ponto_volta = PontoEmbarque.objects.filter(pk=ponto_volta_id).first() if ponto_volta_id else None

        with transaction.atomic():
            if not inscricao:
                # Create new inscription
                inscricao = Inscricao.objects.create(
                    perfil=perfil,
                    ponto_ida=ponto_ida,
                    ponto_volta=ponto_volta,
                    ordem_chegada_ida=timezone.now() if ponto_ida else None,
                    ordem_chegada_volta=timezone.now() if ponto_volta else None,
                )
            else:
                # Update existing inscription
                old_ponto_ida = inscricao.ponto_ida
                old_ponto_volta = inscricao.ponto_volta

                inscricao.ponto_ida = ponto_ida
                inscricao.ponto_volta = ponto_volta

                # If adding a trecho that didn't exist, set ordem_chegada
                if ponto_ida and not inscricao.ordem_chegada_ida:
                    inscricao.ordem_chegada_ida = timezone.now()
                if ponto_volta and not inscricao.ordem_chegada_volta:
                    inscricao.ordem_chegada_volta = timezone.now()

                # If removing a trecho, clear status and ordem
                if not ponto_ida:
                    inscricao.status_ida = ''
                    inscricao.ordem_chegada_ida = None
                if not ponto_volta:
                    inscricao.status_volta = ''
                    inscricao.ordem_chegada_volta = None

                inscricao.save()

            # Assign status via QueueService
            if ponto_ida:
                QueueService.assign_status(inscricao, 'ida')
            if ponto_volta:
                QueueService.assign_status(inscricao, 'volta')

            # If a trecho was removed, promote next in line
            if not ponto_ida and inscricao.status_ida == '':
                QueueService.promote_next('ida')
            if not ponto_volta and inscricao.status_volta == '':
                QueueService.promote_next('volta')

            AuditLog.objects.create(
                executor=request.user.perfil,
                acao=AuditLog.Acao.CONFIG_ALTERADA,
                descricao=f'Inscrição de {perfil.nome_completo} editada pelo admin. IDA: {ponto_ida or "—"}, VOLTA: {ponto_volta or "—"}',
                alvo_perfil=perfil,
            )

        messages.success(request, f'Inscrição de {perfil.nome_completo} atualizada com sucesso!')
        return redirect('admin_panel:admin_inscricoes')


class AdminDeletarInscricaoView(AdminRequiredMixin, View):
    """POST: deleta inscrição de um aluno + promove próximo da fila."""

    def post(self, request, inscricao_id):
        inscricao = get_object_or_404(Inscricao, pk=inscricao_id)
        nome = inscricao.perfil.nome_completo
        trecho = request.GET.get('trecho', '')

        with transaction.atomic():
            had_ida = inscricao.status_ida == 'confirmado'
            had_volta = inscricao.status_volta == 'confirmado'
            inscricao.delete()

            if had_ida:
                QueueService.promote_next('ida')
            if had_volta:
                QueueService.promote_next('volta')

            AuditLog.objects.create(
                executor=request.user.perfil,
                acao=AuditLog.Acao.CONFIG_ALTERADA,
                descricao=f'Inscrição de {nome} removida pelo admin.',
                alvo_perfil=None,
            )

        messages.success(request, f'Inscrição de {nome} removida.')
        return redirect(f'/passageiros/?trecho={trecho}' if trecho else '/passageiros/')


class AdminZerarInscricoesView(AdminRequiredMixin, View):
    """POST: zera TODAS as inscrições (reset da lista semanal)."""

    def post(self, request):
        count = Inscricao.objects.count()
        Inscricao.objects.all().delete()

        AuditLog.objects.create(
            executor=request.user.perfil,
            acao=AuditLog.Acao.CONFIG_ALTERADA,
            descricao=f'Lista de inscrições zerada manualmente. {count} inscrições removidas.',
        )

        messages.success(request, f'Lista zerada! {count} inscrições removidas.')
        return redirect('admin_panel:admin_inscricoes')


class AdminEditarCadastroView(AdminRequiredMixin, View):
    """GET: form para editar perfil. POST: salva alterações nos campos do perfil."""

    def get(self, request, perfil_id):
        perfil = get_object_or_404(Perfil, pk=perfil_id)

        return render(request, 'admin_panel/editar_cadastro.html', {
            'perfil': perfil,
            'show_navbar': True,
            'active_tab': 'admin',
        })

    def post(self, request, perfil_id):
        perfil = get_object_or_404(Perfil, pk=perfil_id)

        nome_completo = request.POST.get('nome_completo', '').strip()
        cpf = request.POST.get('cpf', '').strip()
        instituicao = request.POST.get('instituicao', '').strip()
        curso = request.POST.get('curso', '').strip()
        ano_ingresso = request.POST.get('ano_ingresso', '').strip()
        ano_formatura = request.POST.get('ano_formatura', '').strip()

        # Basic validation
        errors = []
        if not nome_completo:
            errors.append('Nome completo é obrigatório.')
        if cpf and len(cpf) != 11:
            errors.append('CPF deve ter 11 dígitos.')
        if ano_ingresso:
            try:
                ano_ingresso = int(ano_ingresso)
            except ValueError:
                errors.append('Ano de ingresso inválido.')
                ano_ingresso = None
        else:
            ano_ingresso = None
        if ano_formatura:
            try:
                ano_formatura = int(ano_formatura)
            except ValueError:
                errors.append('Ano de formatura inválido.')
                ano_formatura = None
        else:
            ano_formatura = None

        if errors:
            return render(request, 'admin_panel/editar_cadastro.html', {
                'perfil': perfil,
                'errors': errors,
                'show_navbar': True,
                'active_tab': 'admin',
            })

        with transaction.atomic():
            perfil.nome_completo = nome_completo
            perfil.cpf = cpf if cpf else perfil.cpf
            perfil.instituicao = instituicao
            perfil.curso = curso
            perfil.ano_ingresso = ano_ingresso
            perfil.ano_formatura = ano_formatura
            perfil.save(update_fields=[
                'nome_completo', 'cpf', 'instituicao', 'curso',
                'ano_ingresso', 'ano_formatura', 'updated_at'
            ])

            AuditLog.objects.create(
                executor=request.user.perfil,
                acao=AuditLog.Acao.CONFIG_ALTERADA,
                descricao=f'Cadastro de {perfil.nome_completo} editado pelo admin.',
                alvo_perfil=perfil,
            )

        messages.success(request, f'Cadastro de {perfil.nome_completo} atualizado com sucesso!')
        return redirect('admin_panel:admin_cadastro_detail', perfil_id=perfil.pk)
