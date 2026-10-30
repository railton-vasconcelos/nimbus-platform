import csv
import io
import json
import os

from django.conf import settings
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db import transaction, IntegrityError
from django.db.models import Q, Count
from django.http import HttpResponseForbidden, JsonResponse
from django.template.loader import render_to_string
from django.utils import timezone
from django.views import View

from accounts.mixins import AdminRequiredMixin
from accounts.mixins import RecentAuthRequiredMixin
from accounts.models import Perfil
from attendance.models import Falta, Punicao
from core.models import ConfiguracaoOnibus, PontoEmbarque, Inscricao, Instituicao, Curso, TipoDocumento
from core.services import QueueService, TimeWindowEngine
from .forms import ConfigForm
from .models import AuditLog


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
            {
                'title': 'Motivos de Rejeição',
                'description': 'Gerenciar motivos pré-definidos de reprovação',
                'url': 'admin_panel:admin_motivos_rejeicao',
                'icon': 'clipboard-x',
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
        valid_statuses = ['pendente', 'aprovado_prov', 'aprovado', 'reprovado']
        if status not in valid_statuses:
            status = 'pendente'

        ordering = 'created_at' if status == 'pendente' else '-created_at'
        perfis = Perfil.objects.filter(status_analise=status).select_related('user').order_by(ordering)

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

        valid_statuses = ['pendente', 'aprovado_prov', 'aprovado', 'reprovado']
        if status not in valid_statuses:
            status = 'pendente'

        ordering = 'created_at' if status == 'pendente' else '-created_at'
        perfis = Perfil.objects.filter(status_analise=status).select_related('user').order_by(ordering)

        if query:
            perfis = perfis.filter(
                Q(nome_civil__icontains=query) |
                Q(user__email__icontains=query)
            )

        return render(request, 'admin_panel/partials/cadastro_card.html', {
            'perfis': perfis,
            'status_atual': status,
        })


class CadastroDetailView(AdminRequiredMixin, View):
    """Detalhes do cadastro + links para documentos + botões aprovar/rejeitar."""

    def get(self, request, perfil_id):
        from accounts.models import DocumentoAluno
        from attendance.models import Chamada
        from django.utils import timezone
        from datetime import timedelta

        perfil = get_object_or_404(Perfil, pk=perfil_id)

        # Motivos de rejeição pré-cadastrados (gerenciáveis via painel)
        from .models import MotivoRejeicao
        motivos_chips = list(
            MotivoRejeicao.objects.filter(ativo=True).values_list('texto', flat=True)
        )

        # Documentos dinâmicos do aluno
        documentos = list(
            DocumentoAluno.objects.filter(perfil=perfil)
            .select_related('tipo_documento')
            .order_by('tipo_documento__ordem', 'created_at', 'id')
        )

        # Fallback para legados caso perfil não tenha DocumentoAluno mas tenha rg_url / matricula_url
        if not documentos:
            from core.models import TipoDocumento
            if perfil.rg_url:
                tipo_rg = TipoDocumento.objects.filter(nome__icontains='RG').first() or TipoDocumento(nome='Identidade (RG)')
                documentos.append(DocumentoAluno(perfil=perfil, arquivo_url=perfil.rg_url, tipo_documento=tipo_rg))
            if perfil.matricula_url:
                tipo_mat = TipoDocumento.objects.filter(nome__icontains='Matrícula').first() or TipoDocumento(nome='Comprovante de Matrícula')
                documentos.append(DocumentoAluno(perfil=perfil, arquivo_url=perfil.matricula_url, tipo_documento=tipo_mat))

        from collections import defaultdict
        docs_por_tipo = defaultdict(list)
        for doc in documentos:
            docs_por_tipo[doc.tipo_documento_id].append(doc)

        documentos_detalhe = []
        for doc in documentos:
            total_deste_tipo = len(docs_por_tipo[doc.tipo_documento_id])
            pos = docs_por_tipo[doc.tipo_documento_id].index(doc) + 1
            if total_deste_tipo > 1:
                label_arquivo = f"{doc.tipo_documento.nome} (Arquivo {pos} de {total_deste_tipo})"
            else:
                label_arquivo = doc.tipo_documento.nome

            ext = doc.arquivo_url.split('.')[-1].upper() if '.' in doc.arquivo_url else 'DOC'
            is_image = ext.lower() in ('jpg', 'jpeg', 'png', 'webp')
            is_pdf = ext.lower() == 'pdf'

            documentos_detalhe.append({
                'obj': doc,
                'arquivo_url': doc.arquivo_url,
                'label': label_arquivo,
                'tipo_nome': doc.tipo_documento.nome,
                'pos': pos,
                'total': total_deste_tipo,
                'ext': ext,
                'is_image': is_image,
                'is_pdf': is_pdf,
            })

        # Última viagem e recorrência
        ultima_viagem = Chamada.objects.filter(
            perfil=perfil, presente=True, consolidada=True
        ).order_by('-timestamp').first()

        total_viagens = Chamada.objects.filter(
            perfil=perfil, presente=True, consolidada=True
        ).count()

        # Inativo = mais de 30 dias sem viagem
        inativo = False
        dias_sem_viagem = None
        if ultima_viagem:
            dias_sem_viagem = (timezone.now() - ultima_viagem.timestamp).days
            inativo = dias_sem_viagem > 30
        elif perfil.status_analise == 'aprovado':
            # Aprovado mas nunca viajou
            dias_sem_viagem = (timezone.now() - perfil.created_at).days
            inativo = dias_sem_viagem > 30

        # Viagens nos últimos 30 dias
        trinta_dias = timezone.now() - timedelta(days=30)
        viagens_recentes = Chamada.objects.filter(
            perfil=perfil, presente=True, consolidada=True, timestamp__gte=trinta_dias
        ).count()

        return render(request, 'admin_panel/cadastro_detail.html', {
            'perfil': perfil,
            'motivos_chips': motivos_chips,
            'documentos': documentos,
            'documentos_detalhe': documentos_detalhe,
            'ultima_viagem': ultima_viagem,
            'total_viagens': total_viagens,
            'inativo': inativo,
            'dias_sem_viagem': dias_sem_viagem,
            'viagens_recentes': viagens_recentes,
            'show_navbar': False,
            'active_tab': 'admin',
        })


class AprovarCadastroView(AdminRequiredMixin, View):
    """POST: atualiza status para aprovado + AuditLog + notifica aluno."""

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

        # Notificar aluno por email
        try:
            from accounts.services import send_html_email
            from django.conf import settings
            send_html_email(
                subject='Nimbus — Cadastro aprovado!',
                template_name='emails/cadastro_aprovado.html',
                context={
                    'nome': perfil.nome_completo or '',
                    'dashboard_url': settings.SITE_URL + '/',
                },
                recipient_list=[perfil.user.email],
                plain_text=f'Parabéns, {perfil.nome_completo}! Seu cadastro no Nimbus foi aprovado. Você já pode acessar o sistema. Acesse: {settings.SITE_URL}/',
            )
        except Exception:
            pass

        return redirect('admin_panel:admin_cadastros')


class AprovarProvisorioCadastroView(AdminRequiredMixin, View):
    """POST: atualiza status para aprovado_prov + AuditLog + notifica aluno."""

    def post(self, request, perfil_id):
        perfil = get_object_or_404(Perfil, pk=perfil_id)
        motivo = request.POST.get('motivo_provisorio', '').strip() or 'Documentação pendente'

        with transaction.atomic():
            perfil.status_analise = 'aprovado_prov'
            perfil.motivo_rejeicao = motivo
            perfil.save(update_fields=['status_analise', 'motivo_rejeicao', 'updated_at'])

            AuditLog.objects.create(
                executor=request.user.perfil,
                acao=AuditLog.Acao.CADASTRO_APROVADO,
                descricao=f'Cadastro de {perfil.nome_completo} aprovado provisoriamente. Pendência: {motivo}',
                alvo_perfil=perfil,
            )

        # Notificar aluno por email
        try:
            from accounts.services import send_html_email
            from django.conf import settings
            send_html_email(
                subject='Nimbus — Cadastro aprovado (provisório)',
                template_name='emails/cadastro_aprovado.html',
                context={
                    'nome': perfil.nome_completo or '',
                    'dashboard_url': settings.SITE_URL + '/',
                    'provisorio': True,
                    'motivo': motivo,
                },
                recipient_list=[perfil.user.email],
                plain_text=f'{perfil.nome_completo}, seu cadastro no Nimbus foi aprovado provisoriamente. Você pode usar o sistema normalmente, mas deve regularizar assim que possível: {motivo}. Acesse: {settings.SITE_URL}/',
            )
        except Exception:
            pass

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

        # Enviar email de reprovação
        try:
            from accounts.services import send_html_email
            send_html_email(
                subject='Nimbus — Cadastro reprovado',
                template_name='emails/cadastro_reprovado.html',
                context={
                    'nome': perfil.nome_completo or '',
                    'motivo': motivo_final,
                    'login_url': settings.SITE_URL + '/conta/login/',
                },
                recipient_list=[perfil.user.email],
                plain_text=(
                    f'Olá, {perfil.nome_completo}.\n\n'
                    f'Seu cadastro no Nimbus foi reprovado.\n'
                    f'Motivo: {motivo_final}\n\n'
                    f'Acesse {settings.SITE_URL}/conta/login/ para corrigir seus dados.'
                ),
            )
        except Exception:
            pass

        return redirect('admin_panel:admin_cadastros')


class RolesView(AdminRequiredMixin, View):
    """GET: lista alunos aprovados com papel atual + busca HTMX."""

    def get(self, request):
        perfis = Perfil.objects.filter(
            status_analise__in=['aprovado', 'aprovado_prov']
        ).select_related('user').order_by('nome_civil')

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
            status_analise__in=['aprovado', 'aprovado_prov']
        ).select_related('user').order_by('nome_civil')

        if query:
            perfis = perfis.filter(
                Q(nome_civil__icontains=query) |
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
        old_senha_motorista = config.senha_motorista if config else ''
        old_logo = config.logo if config else None
        old_favicon = config.favicon if config else None
        old_logo_municipio = config.logo_municipio if config else None

        if config:
            form = ConfigForm(request.POST, request.FILES, instance=config)
        else:
            form = ConfigForm(request.POST, request.FILES)

        if not form.is_valid():
            return render(request, 'admin_panel/config.html', {
                'form': form,
                'show_navbar': True,
                'active_tab': 'admin',
            })

        with transaction.atomic():
            new_config = form.save(commit=False)
            new_config.pk = 1

            # Preservar logo/favicon se nenhum arquivo novo foi enviado
            if not request.FILES.get('logo') and old_logo:
                new_config.logo = old_logo
            if not request.FILES.get('favicon') and old_favicon:
                new_config.favicon = old_favicon
            if not request.FILES.get('logo_municipio') and old_logo_municipio:
                new_config.logo_municipio = old_logo_municipio

            # Preservar senha do motorista (s? desativa se o usu?rio marcar a op??o explicitamente)
            desativar_motorista = request.POST.get('desativar_senha_motorista') == 'on'
            nova_senha = form.cleaned_data.get('senha_motorista', '').strip()
            if desativar_motorista:
                new_config.senha_motorista = ''
            elif nova_senha:
                new_config.senha_motorista = nova_senha
            else:
                new_config.senha_motorista = old_senha_motorista
            # Modo férias (não está no ModelForm, tratamos manualmente)
            new_config.modo_ferias = request.POST.get('modo_ferias') == 'on'
            ferias_retorno = request.POST.get('ferias_retorno', '').strip()
            if ferias_retorno:
                from datetime import datetime as dt
                try:
                    new_config.ferias_retorno = dt.strptime(ferias_retorno, '%Y-%m-%d').date()
                except ValueError:
                    new_config.ferias_retorno = None
            else:
                new_config.ferias_retorno = None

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


class ResetSemestreView(AdminRequiredMixin, RecentAuthRequiredMixin, View):
    """GET: lista instituições com checkboxes + contagem de afetados.
    POST: executa reset semestral (deleta matrícula, limpa campo, seta status=incompleto).
    """

    def get(self, request):
        janela_aberta = TimeWindowEngine.is_open()

        # Agrupa instituições distintas de perfis aprovados com contagem
        instituicoes = (
            Perfil.objects.filter(status_analise__in=['aprovado', 'aprovado_prov'])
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
            perfis = list(Perfil.objects.filter(
                status_analise__in=['aprovado', 'aprovado_prov'],
                instituicao__in=instituicoes_selecionadas,
            ))

            now = timezone.now()
            for perfil in perfis:
                # Deletar arquivo de matrícula do filesystem
                if perfil.matricula_url:
                    filepath = settings.UPLOAD_DIR / perfil.matricula_url
                    if os.path.isfile(filepath):
                        os.remove(filepath)

                # Preparar campos para bulk update
                perfil.matricula_url = ''
                perfil.status_analise = 'incompleto'
                perfil.ultimo_reset_at = now

            # Atualizar todos de uma vez (1 query ao invés de N)
            if perfis:
                Perfil.objects.bulk_update(
                    perfis, ['matricula_url', 'status_analise', 'ultimo_reset_at'], batch_size=100
                )
            total_resetados = len(perfis)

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

            # Recontar punição — se faltas caem abaixo do threshold, revoga
            from attendance.services import PunishmentEngine
            PunishmentEngine.recontar_punicao(falta.perfil)

            AuditLog.objects.create(
                executor=request.user.perfil,
                acao=AuditLog.Acao.FALTA_REMOVIDA,
                descricao=f'Falta de {falta.perfil.nome_completo} ({falta.trecho} - {falta.data_falta}) removida. Motivo: {motivo}',
                alvo_perfil=falta.perfil,
            )

        next_url = request.POST.get('next', '')
        if next_url == 'geral':
            return redirect('admin_panel:admin_faltas_geral')
        return redirect('admin_panel:admin_faltas', perfil_id=falta.perfil.pk)


class AdminInscricoesView(AdminRequiredMixin, View):
    """Lista alunos aprovados com status de inscrição + busca. Mostra cancelados."""

    def get(self, request):
        query = request.GET.get('q', '').strip()
        filtro = request.GET.get('filtro', 'todos')  # todos, inscritos, cancelados, sem_inscricao

        perfis = Perfil.objects.filter(
            status_analise__in=['aprovado', 'aprovado_prov']
        ).select_related('user').order_by('nome_civil')

        if query:
            perfis = perfis.filter(
                Q(nome_civil__icontains=query) |
                Q(user__email__icontains=query)
            )

        # Buscar todas as inscrições de uma vez (1 query ao invés de N)
        perfil_ids = list(perfis.values_list('pk', flat=True))
        inscricoes_map = {
            insc.perfil_id: insc
            for insc in Inscricao.objects.filter(perfil_id__in=perfil_ids)
        }

        perfis_with_inscricao = []
        for perfil in perfis:
            inscricao = inscricoes_map.get(perfil.pk)

            # Filtro
            if filtro == 'inscritos':
                if not inscricao or (inscricao.status_ida not in ('confirmado', 'lista_espera') and inscricao.status_volta not in ('confirmado', 'lista_espera')):
                    continue
            elif filtro == 'cancelados':
                if not inscricao or (inscricao.status_ida != 'cancelado' and inscricao.status_volta != 'cancelado'):
                    continue
            elif filtro == 'sem_inscricao':
                if inscricao:
                    continue

            perfis_with_inscricao.append({
                'perfil': perfil,
                'inscricao': inscricao,
            })

        pontos_ida = PontoEmbarque.ativos_ida()
        pontos_volta = PontoEmbarque.ativos_volta()

        return render(request, 'admin_panel/inscricoes.html', {
            'perfis_with_inscricao': perfis_with_inscricao,
            'query': query,
            'filtro': filtro,
            'pontos_ida': pontos_ida,
            'pontos_volta': pontos_volta,
            'show_navbar': True,
            'active_tab': 'admin',
        })


class AdminEditarInscricaoView(AdminRequiredMixin, View):
    """GET: form para editar inscrição. POST: salva alterações usando QueueService."""

    def get(self, request, perfil_id):
        perfil = get_object_or_404(Perfil, pk=perfil_id, status_analise__in=['aprovado', 'aprovado_prov'])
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
        perfil = get_object_or_404(Perfil, pk=perfil_id, status_analise__in=['aprovado', 'aprovado_prov'])
        inscricao = Inscricao.objects.filter(perfil=perfil).first()

        ponto_ida_id = request.POST.get('ponto_ida', '').strip()
        ponto_volta_id = request.POST.get('ponto_volta', '').strip()

        ponto_ida = PontoEmbarque.objects.filter(pk=ponto_ida_id).first() if ponto_ida_id else None
        ponto_volta = PontoEmbarque.objects.filter(pk=ponto_volta_id).first() if ponto_volta_id else None

        # Blindagem: passageiro punido não pode ser inscrito
        from attendance.services import PunishmentEngine
        if (ponto_ida or ponto_volta) and PunishmentEngine.is_punido(perfil):
            messages.error(request, f'O aluno {perfil.nome_completo} está suspenso por faltas e não pode ser inscrito.')
            return redirect('admin_panel:admin_inscricoes')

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

            # Alerta de overbooking
            config = ConfiguracaoOnibus.load()
            if config:
                for t in ('ida', 'volta'):
                    count = Inscricao.objects.filter(**{f'status_{t}': 'confirmado'}).count()
                    if count > config.capacidade:
                        AuditLog.objects.create(
                            executor=request.user.perfil,
                            acao=AuditLog.Acao.CONFIG_ALTERADA,
                            descricao=f'ALERTA: Overbooking {t.upper()} — {count}/{config.capacidade} confirmados.',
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
    """POST: zera TODAS as inscrições (reset da lista semanal). Requer senha."""

    def post(self, request):
        password = request.POST.get('password', '')
        if not request.user.check_password(password):
            messages.error(request, 'Senha incorreta.')
            return redirect('admin_panel:admin_config')

        count = Inscricao.objects.count()
        Inscricao.objects.all().delete()

        AuditLog.objects.create(
            executor=request.user.perfil,
            acao=AuditLog.Acao.CONFIG_ALTERADA,
            descricao=f'Lista de inscrições zerada manualmente. {count} inscrições removidas.',
        )

        messages.success(request, f'Lista zerada! {count} inscrições removidas.')
        return redirect('admin_panel:admin_config')


class AdminEditarCadastroView(AdminRequiredMixin, View):
    """GET: form para editar perfil. POST: salva alterações nos campos do perfil."""

    def get(self, request, perfil_id):
        perfil = get_object_or_404(Perfil, pk=perfil_id)
        instituicoes = Instituicao.objects.filter(ativo=True).order_by('nome')
        cursos = Curso.objects.filter(ativo=True).order_by('nome')

        return render(request, 'admin_panel/editar_cadastro.html', {
            'perfil': perfil,
            'instituicoes': instituicoes,
            'cursos': cursos,
            'show_navbar': True,
            'active_tab': 'admin',
        })

    def post(self, request, perfil_id):
        import re
        perfil = get_object_or_404(Perfil, pk=perfil_id)

        nome_completo = request.POST.get('nome_completo', '').strip()
        cpf = request.POST.get('cpf', '').strip()
        whatsapp = request.POST.get('whatsapp', '').strip()
        instituicao = request.POST.get('instituicao', '').strip()
        curso = request.POST.get('curso', '').strip()
        ano_ingresso = request.POST.get('ano_ingresso', '').strip()
        ano_formatura = request.POST.get('ano_formatura', '').strip()

        # Validation
        errors = []
        if not nome_completo:
            errors.append('Nome completo é obrigatório.')

        # CPF: extrair dígitos, ignorar se contém * (mascarado = não alterou)
        cpf_digits = re.sub(r'[^0-9]', '', cpf)
        cpf_has_mask = '*' in cpf
        if cpf and not cpf_has_mask and len(cpf_digits) != 11:
            errors.append('CPF deve ter 11 dígitos.')

        # Validar formato AAAA.S
        if ano_ingresso:
            if not re.match(r'^\d{4}\.[12]$', ano_ingresso):
                errors.append('Ano de ingresso deve estar no formato AAAA.S (ex: 2022.1)')
        if ano_formatura:
            if not re.match(r'^\d{4}\.[12]$', ano_formatura):
                errors.append('Ano de formatura deve estar no formato AAAA.S (ex: 2026.2)')

        # Validação cruzada: ingresso não pode ser >= formatura
        if ano_ingresso and ano_formatura and not errors:
            try:
                ing_parts = ano_ingresso.split('.')
                form_parts = ano_formatura.split('.')
                if (int(ing_parts[0]), int(ing_parts[1])) >= (int(form_parts[0]), int(form_parts[1])):
                    errors.append('A data de formatura deve ser posterior à data de ingresso.')
            except (ValueError, IndexError):
                pass

        if errors:
            instituicoes = Instituicao.objects.filter(ativo=True).order_by('nome')
            cursos = Curso.objects.filter(ativo=True).order_by('nome')
            return render(request, 'admin_panel/editar_cadastro.html', {
                'perfil': perfil,
                'instituicoes': instituicoes,
                'cursos': cursos,
                'errors': errors,
                'show_navbar': True,
                'active_tab': 'admin',
            })

        with transaction.atomic():
            perfil.nome_completo = nome_completo
            # Só atualiza CPF se fornecido como 11 dígitos puros (ignora mascarado)
            if cpf_digits and len(cpf_digits) == 11 and not cpf_has_mask:
                perfil.cpf = cpf_digits
            # WhatsApp: limpar formatação
            whatsapp_digits = re.sub(r'[^0-9]', '', whatsapp)
            perfil.whatsapp = whatsapp_digits
            perfil.instituicao = instituicao
            perfil.curso = curso
            perfil.ano_ingresso = ano_ingresso
            perfil.ano_formatura = ano_formatura
            perfil.save(update_fields=[
                'nome_civil', 'cpf', 'whatsapp', 'instituicao', 'curso',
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


class AdminDeletarCadastroView(AdminRequiredMixin, RecentAuthRequiredMixin, View):
    """POST: deleta cadastro (User + Perfil) permanentemente com AuditLog."""

    def post(self, request, perfil_id):
        perfil = get_object_or_404(Perfil, pk=perfil_id)

        # Impedir auto-exclusão
        if perfil.pk == request.user.perfil.pk:
            messages.error(request, 'Você não pode deletar seu próprio cadastro.')
            return redirect('admin_panel:admin_cadastro_detail', perfil_id=perfil.pk)

        nome = perfil.nome_completo or perfil.user.email
        email = perfil.user.email

        with transaction.atomic():
            # Deletar arquivos de documentos do filesystem
            if perfil.rg_url:
                filepath = settings.UPLOAD_DIR / perfil.rg_url
                if os.path.isfile(filepath):
                    os.remove(filepath)
            if perfil.matricula_url:
                filepath = settings.UPLOAD_DIR / perfil.matricula_url
                if os.path.isfile(filepath):
                    os.remove(filepath)

            # Deletar inscrições associadas
            Inscricao.objects.filter(perfil=perfil).delete()

            # Registrar antes de deletar
            AuditLog.objects.create(
                executor=request.user.perfil,
                acao=AuditLog.Acao.CADASTRO_DELETADO,
                descricao=f'Cadastro de {nome} ({email}) deletado permanentemente.',
                alvo_perfil=None,  # será nulo porque o perfil será deletado
            )

            # Deletar User (cascade deleta Perfil, Chamada, Falta, Punicao, etc.)
            perfil.user.delete()

        messages.success(request, f'Cadastro de {nome} deletado permanentemente.')
        return redirect('admin_panel:admin_cadastros')


class InstituicoesView(AdminRequiredMixin, View):
    """GET: lista instituições e cursos (independentes). POST: adiciona instituição."""

    def get(self, request):
        instituicoes = Instituicao.objects.all()
        cursos = Curso.objects.all()
        return render(request, 'admin_panel/instituicoes.html', {
            'instituicoes': instituicoes,
            'cursos': cursos,
            'show_navbar': True,
            'active_tab': 'admin',
        })

    def post(self, request):
        nome = request.POST.get('nome', '').strip()
        tipo = request.POST.get('tipo', 'instituicao')
        if nome:
            if tipo == 'curso':
                Curso.objects.get_or_create(nome=nome)
            else:
                Instituicao.objects.get_or_create(nome=nome)
        return redirect('admin_panel:admin_instituicoes')


class DeletarInstituicaoView(AdminRequiredMixin, View):
    """POST: deleta instituição."""

    def post(self, request, instituicao_id):
        instituicao = get_object_or_404(Instituicao, pk=instituicao_id)
        instituicao.delete()
        return redirect('admin_panel:admin_instituicoes')


class DeletarCursoView(AdminRequiredMixin, View):
    """POST: deleta um curso."""

    def post(self, request, curso_id):
        curso = get_object_or_404(Curso, pk=curso_id)
        curso.delete()
        return redirect('admin_panel:admin_instituicoes')


class ImportarCSVView(AdminRequiredMixin, View):
    """POST: importa CSV de instituições OU cursos (um por vez).
    
    Formato: uma coluna com um nome por linha.
    O campo 'tipo' define se é 'instituicao' ou 'curso'.
    """

    MAX_FILE_SIZE = 1 * 1024 * 1024  # 1MB
    MAX_ROWS = 500

    def post(self, request):
        csv_file = request.FILES.get('csv_file')
        tipo = request.POST.get('tipo', 'instituicao')

        if not csv_file:
            messages.error(request, 'Nenhum arquivo selecionado.')
            return redirect('admin_panel:admin_instituicoes')

        if not csv_file.name.endswith('.csv'):
            messages.error(request, 'O arquivo deve ser .csv')
            return redirect('admin_panel:admin_instituicoes')

        if csv_file.size > self.MAX_FILE_SIZE:
            messages.error(request, 'Arquivo muito grande. Máximo permitido: 1MB.')
            return redirect('admin_panel:admin_instituicoes')

        try:
            decoded = csv_file.read().decode('utf-8-sig')
            reader = csv.reader(io.StringIO(decoded))
            total = 0
            rows_processed = 0

            for row in reader:
                if rows_processed >= self.MAX_ROWS:
                    messages.warning(request, f'Limite de {self.MAX_ROWS} linhas atingido. Restante ignorado.')
                    break

                if not row or not row[0].strip():
                    continue
                nome = row[0].strip()
                # Pula cabeçalho
                if nome.lower() in ('instituicao', 'instituição', 'curso', 'nome'):
                    continue

                rows_processed += 1

                if tipo == 'curso':
                    _, created = Curso.objects.get_or_create(nome=nome)
                else:
                    _, created = Instituicao.objects.get_or_create(nome=nome)

                if created:
                    total += 1

            label = 'curso(s)' if tipo == 'curso' else 'instituição(ões)'
            messages.success(request, f'{total} {label} adicionado(s) via CSV.')
        except Exception as e:
            messages.error(request, f'Erro ao processar CSV: {str(e)}')

        return redirect('admin_panel:admin_instituicoes')


class ToggleFormularioView(AdminRequiredMixin, View):
    """POST: alterna override do formulário entre aberto/fechado/automático."""

    def post(self, request):
        config = ConfiguracaoOnibus.load()
        if not config:
            messages.error(request, 'Configure o sistema primeiro.')
            return redirect('admin_panel:admin_config')

        acao = request.POST.get('acao', '').strip()

        if acao == 'abrir':
            config.override_janela = 'aberto'
        elif acao == 'fechar':
            config.override_janela = 'fechado'
        else:
            config.override_janela = ''

        config.save(update_fields=['override_janela', 'updated_at'])

        # Push notification quando abre
        if acao == 'abrir':
            from accounts.push import send_push_to_all
            send_push_to_all('Inscrições abertas!', 'O formulário foi aberto manualmente. Garanta sua vaga.')

        # Push alerta de lotação quando fecha
        if acao == 'fechar':
            espera_ida = Inscricao.objects.filter(status_ida='lista_espera').count()
            espera_volta = Inscricao.objects.filter(status_volta='lista_espera').count()
            if espera_ida > 0 or espera_volta > 0:
                from accounts.push import send_push_to_perfil
                # Notifica admins
                from accounts.models import Perfil
                admins = Perfil.objects.filter(role='admin', push_subscription__isnull=False)
                for adm in admins:
                    send_push_to_perfil(adm, 'Alerta de lotação', f'{espera_ida + espera_volta} pessoa(s) ficaram na lista de espera.')

        labels = {'aberto': 'ABERTO manualmente', 'fechado': 'FECHADO manualmente', '': 'modo automático'}
        messages.success(request, f'Formulário agora está em {labels[config.override_janela]}.')

        AuditLog.objects.create(
            executor=request.user.perfil,
            acao=AuditLog.Acao.CONFIG_ALTERADA,
            descricao=f'Override do formulário alterado para: {labels[config.override_janela]}.',
        )

        return redirect('admin_panel:admin_config')


class EnviarNotificacaoView(AdminRequiredMixin, View):
    """GET: form para enviar push manual. POST: envia para todos."""

    def get(self, request):
        return render(request, 'admin_panel/enviar_notificacao.html', {
            'show_navbar': True,
            'active_tab': 'admin',
        })

    def post(self, request):
        titulo = request.POST.get('titulo', '').strip()
        corpo = request.POST.get('corpo', '').strip()

        if not titulo or not corpo:
            messages.error(request, 'Preencha título e corpo.')
            return redirect('admin_panel:admin_enviar_notificacao')

        from accounts.push import send_push_to_all
        sent = send_push_to_all(titulo, corpo)

        AuditLog.objects.create(
            executor=request.user.perfil,
            acao=AuditLog.Acao.CONFIG_ALTERADA,
            descricao=f'Notificação push enviada: "{titulo}" — {sent} entregue(s).',
        )

        messages.success(request, f'Notificação enviada para {sent} usuário(s).')
        return redirect('admin_panel:admin_enviar_notificacao')


class ExportarListaPDFView(AdminRequiredMixin, View):
    """GET: exporta lista de passageiros — CSV ou HTML imprimível."""

    def get(self, request):
        from django.http import HttpResponse
        from django.utils import timezone

        trecho = request.GET.get('trecho', 'ida')
        formato = request.GET.get('formato', 'csv')

        if trecho == 'volta':
            inscricoes = Inscricao.objects.filter(
                status_volta__in=['confirmado', 'lista_espera']
            ).select_related('perfil', 'ponto_volta').order_by('ordem_chegada_volta', 'id')
        else:
            inscricoes = Inscricao.objects.filter(
                status_ida__in=['confirmado', 'lista_espera']
            ).select_related('perfil', 'ponto_ida').order_by('ordem_chegada_ida', 'id')

        if formato in ('print', 'pdf'):
            from core.pdf_utils import gerar_pdf_lista_passageiros
            return gerar_pdf_lista_passageiros(trecho)

        if formato == 'html_print':
            total_confirmados = inscricoes.filter(**{f'status_{trecho}': 'confirmado'}).count()
            total_espera = inscricoes.filter(**{f'status_{trecho}': 'lista_espera'}).count()
            
            # Obter logo do município
            config = ConfiguracaoOnibus.load()
            logo_url = ''
            if config and config.logo_municipio:
                logo_url = request.build_absolute_uri(config.logo_municipio.url)
            
            return render(request, 'admin_panel/lista_print.html', {
                'inscricoes': inscricoes,
                'trecho': trecho,
                'total': inscricoes.count(),
                'total_confirmados': total_confirmados,
                'total_espera': total_espera,
                'data': timezone.localtime().strftime("%d/%m/%Y %H:%M"),
                'logo_url': logo_url,
            })

        # CSV
        lines = []
        lines.append(f'LISTA DE PASSAGEIROS — {trecho.upper()}')
        lines.append(f'Gerado em: {timezone.localtime().strftime("%d/%m/%Y %H:%M")}')
        lines.append(f'Total: {inscricoes.count()} passageiros')
        lines.append('')
        lines.append('Nº,Nome,Ponto de Embarque,Status')

        for i, insc in enumerate(inscricoes, 1):
            ponto = insc.ponto_ida.nome if trecho == 'ida' else insc.ponto_volta.nome
            status = getattr(insc, f'status_{trecho}', '')
            status_label = 'Confirmado' if status == 'confirmado' else 'Lista de Espera'
            lines.append(f'{i},{insc.perfil.nome_completo},{ponto},{status_label}')

        content = '\n'.join(lines)
        response = HttpResponse(content, content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="lista_{trecho}_{timezone.localdate()}.csv"'
        return response


class MetricasView(AdminRequiredMixin, View):
    """GET: dashboard com métricas de uso."""

    def get(self, request):
        from django.db.models import Count
        from django.utils import timezone
        from attendance.models import Falta, Punicao

        config = ConfiguracaoOnibus.load()

        # Inscrições atuais
        total_ida_confirmados = Inscricao.objects.filter(status_ida='confirmado').count()
        total_volta_confirmados = Inscricao.objects.filter(status_volta='confirmado').count()
        total_ida_espera = Inscricao.objects.filter(status_ida='lista_espera').count()
        total_volta_espera = Inscricao.objects.filter(status_volta='lista_espera').count()
        total_cancelados = Inscricao.objects.filter(status_ida='cancelado').count() + Inscricao.objects.filter(status_volta='cancelado').count()

        # Pontos mais populares
        pontos_ida = (
            Inscricao.objects.filter(status_ida='confirmado', ponto_ida__isnull=False)
            .values('ponto_ida__nome')
            .annotate(total=Count('id'))
            .order_by('-total')[:5]
        )
        pontos_volta = (
            Inscricao.objects.filter(status_volta='confirmado', ponto_volta__isnull=False)
            .values('ponto_volta__nome')
            .annotate(total=Count('id'))
            .order_by('-total')[:5]
        )

        # Faltas e punições
        today = timezone.localdate()
        faltas_ativas = Falta.objects.filter(data_expiracao__gte=today, removida=False, consumida_por_punicao=False).count()
        punicoes_ativas = Punicao.objects.filter(data_fim__gte=today).count()

        # Alunos cadastrados
        from accounts.models import Perfil
        total_aprovados = Perfil.objects.filter(status_analise__in=['aprovado', 'aprovado_prov']).count()
        total_pendentes = Perfil.objects.filter(status_analise='pendente').count()

        # Capacidade
        capacidade = config.capacidade if config else 0
        ocupacao_ida = (total_ida_confirmados / capacidade * 100) if capacidade else 0
        ocupacao_volta = (total_volta_confirmados / capacidade * 100) if capacidade else 0

        context = {
            'total_ida_confirmados': total_ida_confirmados,
            'total_volta_confirmados': total_volta_confirmados,
            'total_ida_espera': total_ida_espera,
            'total_volta_espera': total_volta_espera,
            'total_cancelados': total_cancelados,
            'pontos_ida': pontos_ida,
            'pontos_volta': pontos_volta,
            'faltas_ativas': faltas_ativas,
            'punicoes_ativas': punicoes_ativas,
            'total_aprovados': total_aprovados,
            'total_pendentes': total_pendentes,
            'capacidade': capacidade,
            'ocupacao_ida': int(ocupacao_ida),
            'ocupacao_volta': int(ocupacao_volta),
            'show_navbar': True,
            'active_tab': 'admin',
        }
        return render(request, 'admin_panel/metricas.html', context)


class TiposDocumentoView(AdminRequiredMixin, View):
    """GET: lista tipos de documento. POST: cria novo tipo."""

    def get(self, request):
        tipos = TipoDocumento.objects.all()
        return render(request, 'admin_panel/tipos_documento.html', {
            'tipos': tipos,
            'show_navbar': True,
            'active_tab': 'admin',
        })

    def post(self, request):
        nome = request.POST.get('nome', '').strip()
        descricao = request.POST.get('descricao', '').strip()
        formato = request.POST.get('formato_aceito', 'ambos')
        politica = request.POST.get('politica', 'novos')
        obrigatorio = request.POST.get('obrigatorio') == 'on'

        if not nome:
            messages.error(request, 'Nome é obrigatório.')
            return redirect('admin_panel:admin_tipos_documento')

        if formato not in ('imagem', 'pdf', 'ambos'):
            formato = 'ambos'
        if politica not in ('todos', 'novos', 'proximo_reset'):
            politica = 'novos'

        TipoDocumento.objects.create(
            nome=nome,
            descricao=descricao,
            formato_aceito=formato,
            politica=politica,
            obrigatorio=obrigatorio,
            ordem=TipoDocumento.objects.count(),
        )

        AuditLog.objects.create(
            executor=request.user.perfil,
            acao=AuditLog.Acao.CONFIG_ALTERADA,
            descricao=f'Tipo de documento "{nome}" criado (política: {politica}).',
        )

        messages.success(request, f'Tipo de documento "{nome}" criado.')
        return redirect('admin_panel:admin_tipos_documento')


class EditarTipoDocumentoView(AdminRequiredMixin, View):
    """GET: form edição. POST: salva."""

    def get(self, request, tipo_id):
        tipo = get_object_or_404(TipoDocumento, pk=tipo_id)
        return render(request, 'admin_panel/editar_tipo_documento.html', {
            'tipo': tipo,
            'show_navbar': True,
            'active_tab': 'admin',
        })

    def post(self, request, tipo_id):
        tipo = get_object_or_404(TipoDocumento, pk=tipo_id)

        nome = request.POST.get('nome', '').strip()
        descricao = request.POST.get('descricao', '').strip()
        formato = request.POST.get('formato_aceito', 'ambos')
        politica = request.POST.get('politica', 'novos')
        obrigatorio = request.POST.get('obrigatorio') == 'on'

        if not nome:
            messages.error(request, 'Nome é obrigatório.')
            return redirect('admin_panel:admin_editar_tipo_doc', tipo_id=tipo.pk)

        tipo.nome = nome
        tipo.descricao = descricao
        tipo.formato_aceito = formato
        tipo.politica = politica
        tipo.obrigatorio = obrigatorio
        tipo.save()

        AuditLog.objects.create(
            executor=request.user.perfil,
            acao=AuditLog.Acao.CONFIG_ALTERADA,
            descricao=f'Tipo de documento "{nome}" editado.',
        )

        messages.success(request, f'Tipo de documento "{nome}" atualizado.')
        return redirect('admin_panel:admin_tipos_documento')


class ToggleTipoDocumentoView(AdminRequiredMixin, View):
    """POST: ativa/desativa tipo de documento."""

    def post(self, request, tipo_id):
        tipo = get_object_or_404(TipoDocumento, pk=tipo_id)
        tipo.ativo = not tipo.ativo
        tipo.save(update_fields=['ativo', 'updated_at'])

        status = 'ativado' if tipo.ativo else 'desativado'
        AuditLog.objects.create(
            executor=request.user.perfil,
            acao=AuditLog.Acao.CONFIG_ALTERADA,
            descricao=f'Tipo de documento "{tipo.nome}" {status}.',
        )

        messages.success(request, f'"{tipo.nome}" {status}.')
        return redirect('admin_panel:admin_tipos_documento')


class AdminFaltasGeralView(AdminRequiredMixin, View):
    """GET: lista todas as faltas ativas do sistema com busca."""

    def get(self, request):
        query = request.GET.get('q', '').strip()
        mostrar = request.GET.get('mostrar', 'ativas')

        qs = Falta.objects.select_related('perfil').order_by('-created_at')

        if mostrar == 'ativas':
            today = timezone.localdate()
            qs = qs.filter(removida=False, consumida_por_punicao=False, data_expiracao__gte=today)
        elif mostrar == 'removidas':
            qs = qs.filter(removida=True)

        if query:
            qs = qs.filter(
                Q(perfil__nome_civil__icontains=query) |
                Q(perfil__user__email__icontains=query)
            )

        return render(request, 'admin_panel/faltas_geral.html', {
            'faltas': qs[:100],
            'query': query,
            'mostrar': mostrar,
            'show_navbar': True,
            'active_tab': 'admin',
        })


class AdminEditarFaltaView(AdminRequiredMixin, View):
    """GET: form de edição. POST: salva alterações na falta."""

    def get(self, request, falta_id):
        falta = get_object_or_404(Falta, pk=falta_id)
        return render(request, 'admin_panel/editar_falta.html', {
            'falta': falta,
            'show_navbar': True,
            'active_tab': 'admin',
        })

    def post(self, request, falta_id):
        from datetime import date as dt_date
        falta = get_object_or_404(Falta, pk=falta_id)

        trecho = request.POST.get('trecho', '').strip()
        data_falta_str = request.POST.get('data_falta', '').strip()

        if trecho in ('ida', 'volta'):
            falta.trecho = trecho

        if data_falta_str:
            try:
                parts = data_falta_str.split('-')
                falta.data_falta = dt_date(int(parts[0]), int(parts[1]), int(parts[2]))
                from datetime import timedelta
                falta.data_expiracao = falta.data_falta + timedelta(days=30)
            except (ValueError, IndexError):
                pass

        falta.save()

        AuditLog.objects.create(
            executor=request.user.perfil,
            acao=AuditLog.Acao.FALTA_REMOVIDA,
            descricao=f'Falta de {falta.perfil.nome_completo} editada (trecho={falta.trecho}, data={falta.data_falta}).',
            alvo_perfil=falta.perfil,
        )

        messages.success(request, 'Falta atualizada.')
        return redirect('admin_panel:admin_faltas_geral')


class AdminRateLimitView(AdminRequiredMixin, View):
    """GET: lista IPs bloqueados por rate limit. POST: limpar cache individual ou geral."""

    def get(self, request):
        from django.core.cache import cache
        import os
        from pathlib import Path

        blocked_entries = []

        # Scan cache directory for ratelimit entries
        cache_dir = settings.CACHES['default'].get('LOCATION', '')
        if cache_dir and os.path.isdir(cache_dir):
            import glob
            # File-based cache stores files with cache key encoded in the filename
            # We need to inspect cache keys directly
            pass

        # Try to list known blocks by scanning common patterns
        paths_to_check = [
            '/conta/login/',
            '/conta/registro/',
            '/conta/senha/reset/',
            '/django-admin/login/',
        ]

        # Since file-based cache doesn't support key listing easily,
        # we check known IPs from security logs or scan cache entries
        # For now, scan the cache files and decode them
        try:
            from django.core.cache.backends.filebased import FileBasedCache
            cache_backend = cache._cache if hasattr(cache, '_cache') else cache
            cache_location = Path(settings.CACHES['default']['LOCATION'])

            if cache_location.exists():
                import hashlib
                import pickle

                for cache_file in cache_location.rglob('*'):
                    if cache_file.is_file():
                        try:
                            with open(cache_file, 'rb') as f:
                                content = pickle.load(f)
                                # content is (expiry, value)
                                if isinstance(content, tuple) and len(content) == 2:
                                    # Try to extract key from file path
                                    pass
                        except Exception:
                            continue
        except Exception:
            pass

        # Fallback: check common IPs via cache.get with known patterns
        # List all block keys we can find
        import time as _time
        known_ips = set()

        # Try reading security log for recently blocked IPs
        log_path = settings.BASE_DIR / 'data' / 'logs' / 'security.log'
        if os.path.isfile(log_path):
            try:
                with open(log_path, 'r') as f:
                    lines = f.readlines()[-200:]  # últimas 200 linhas
                for line in lines:
                    if 'Rate limit' in line and 'ip=' in line:
                        # Extract IP
                        import re
                        match = re.search(r'ip=([^\s]+)', line)
                        if match:
                            known_ips.add(match.group(1))
            except Exception:
                pass

        # Check each known IP for active blocks
        for ip in known_ips:
            for path in paths_to_check:
                block_key = f'ratelimit_block:{path}:{ip}'
                block_until = cache.get(block_key)
                if block_until:
                    remaining = int(block_until - _time.time())
                    if remaining > 0:
                        attempts_key = f'ratelimit:{path}:{ip}'
                        strikes_key = f'ratelimit_strikes:{path}:{ip}'
                        blocked_entries.append({
                            'ip': ip,
                            'path': path,
                            'remaining_seconds': remaining,
                            'remaining_minutes': max(1, remaining // 60),
                            'strikes': cache.get(strikes_key, 0),
                            'attempts': cache.get(attempts_key, 0),
                        })

        return render(request, 'admin_panel/rate_limit.html', {
            'blocked_entries': blocked_entries,
            'known_ips': sorted(known_ips),
            'show_navbar': True,
            'active_tab': 'admin',
        })

    def post(self, request):
        from django.core.cache import cache

        action = request.POST.get('action', '')
        ip = request.POST.get('ip', '').strip()

        paths_to_check = [
            '/conta/login/',
            '/conta/registro/',
            '/conta/senha/reset/',
            '/django-admin/login/',
            '/conta/push/subscribe/',
        ]

        if action == 'clear_all':
            # Limpar todo o cache de rate limit
            for path in paths_to_check:
                # We can't enumerate all IPs, but we can clear the entire cache
                pass
            # Clear entire cache (rate limit is the primary user)
            cache.clear()
            AuditLog.objects.create(
                executor=request.user.perfil,
                acao=AuditLog.Acao.CONFIG_ALTERADA,
                descricao='Cache de rate limit limpo completamente.',
            )
            messages.success(request, 'Cache de rate limit limpo com sucesso!')

        elif action == 'clear_ip' and ip:
            # Limpar cache para um IP específico
            for path in paths_to_check:
                cache.delete(f'ratelimit:{path}:{ip}')
                cache.delete(f'ratelimit_block:{path}:{ip}')
                cache.delete(f'ratelimit_strikes:{path}:{ip}')
            AuditLog.objects.create(
                executor=request.user.perfil,
                acao=AuditLog.Acao.CONFIG_ALTERADA,
                descricao=f'Cache de rate limit limpo para IP: {ip}',
            )
            messages.success(request, f'Rate limit resetado para o IP {ip}.')

        return redirect('admin_panel:admin_rate_limit')


class AdminZerarInscricaoIndividualView(AdminRequiredMixin, View):
    """POST: zera inscrição de um perfil específico + promote next."""

    def post(self, request, perfil_id):
        perfil = get_object_or_404(Perfil, pk=perfil_id, status_analise__in=['aprovado', 'aprovado_prov'])
        inscricao = Inscricao.objects.filter(perfil=perfil).first()

        if not inscricao:
            messages.warning(request, f'{perfil.nome_completo} não tem inscrição ativa.')
            return redirect('admin_panel:admin_inscricoes')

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
                descricao=f'Inscrição de {perfil.nome_completo} zerada individualmente.',
                alvo_perfil=perfil,
            )

        messages.success(request, f'Inscrição de {perfil.nome_completo} removida.')
        return redirect('admin_panel:admin_inscricoes')


class AdminReinserirInscricaoView(AdminRequiredMixin, View):
    """POST: reinsere aluno na fila de um trecho (vai pro final da lista)."""

    def post(self, request, perfil_id):
        perfil = get_object_or_404(Perfil, pk=perfil_id, status_analise__in=['aprovado', 'aprovado_prov'])
        trecho = request.POST.get('trecho', '').strip()

        if trecho not in ('ida', 'volta'):
            messages.error(request, 'Trecho inválido.')
            return redirect('admin_panel:admin_inscricoes')

        ponto_id = request.POST.get('ponto_id', '').strip()
        ponto = PontoEmbarque.objects.filter(pk=ponto_id).first() if ponto_id else None

        if not ponto:
            # Usar primeiro ponto ativo do trecho
            if trecho == 'ida':
                ponto = PontoEmbarque.ativos_ida().first()
            else:
                ponto = PontoEmbarque.ativos_volta().first()

        if not ponto:
            messages.error(request, 'Nenhum ponto de embarque ativo para este trecho.')
            return redirect('admin_panel:admin_inscricoes')

        # Blindagem: passageiro punido não pode ser reinserido
        from attendance.services import PunishmentEngine
        if PunishmentEngine.is_punido(perfil):
            messages.error(request, f'O aluno {perfil.nome_completo} está suspenso por faltas e não pode ser reinserido.')
            return redirect('admin_panel:admin_inscricoes')

        now = timezone.now()

        with transaction.atomic():
            inscricao, created = Inscricao.objects.get_or_create(
                perfil=perfil,
                defaults={
                    f'ponto_{trecho}': ponto,
                    f'ordem_chegada_{trecho}': now,
                }
            )

            if not created:
                # Atualizar inscrição existente para o trecho
                setattr(inscricao, f'ponto_{trecho}', ponto)
                setattr(inscricao, f'ordem_chegada_{trecho}', now)
                setattr(inscricao, f'status_{trecho}', '')
                inscricao.save()

            # Assign status via QueueService
            QueueService.assign_status(inscricao, trecho)

            AuditLog.objects.create(
                executor=request.user.perfil,
                acao=AuditLog.Acao.CONFIG_ALTERADA,
                descricao=f'{perfil.nome_completo} reinserido na fila de {trecho.upper()} pelo admin.',
                alvo_perfil=perfil,
            )

        messages.success(request, f'{perfil.nome_completo} reinserido na fila de {trecho.upper()}.')
        return redirect('admin_panel:admin_inscricoes')


class ExportarListaXLSXView(AdminRequiredMixin, View):
    """GET: exporta lista de passageiros em XLSX com opção de trecho."""

    def get(self, request):
        from django.http import HttpResponse
        from django.utils import timezone
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

        trecho = request.GET.get('trecho', 'ambos')  # ida, volta, ambos
        formato = request.GET.get('formato', 'xlsx')

        # PDF export (direto) ou HTML print
        if formato in ('print', 'pdf'):
            from core.pdf_utils import gerar_pdf_lista_passageiros
            return gerar_pdf_lista_passageiros(trecho)

        if formato == 'html_print':
            inscricoes_ida = Inscricao.objects.filter(
                status_ida__in=['confirmado', 'lista_espera']
            ).select_related('perfil', 'ponto_ida').order_by('ordem_chegada_ida', 'id')
            inscricoes_volta = Inscricao.objects.filter(
                status_volta__in=['confirmado', 'lista_espera']
            ).select_related('perfil', 'ponto_volta').order_by('ordem_chegada_volta', 'id')

            # Obter logo do município
            config = ConfiguracaoOnibus.load()
            logo_url = ''
            if config and config.logo_municipio:
                logo_url = request.build_absolute_uri(config.logo_municipio.url)

            context = {
                'trecho': trecho,
                'data': timezone.localtime().strftime("%d/%m/%Y %H:%M"),
                'logo_url': logo_url,
            }
            if trecho == 'ida':
                context['inscricoes'] = inscricoes_ida
                context['total'] = inscricoes_ida.count()
                context['total_confirmados'] = inscricoes_ida.filter(status_ida='confirmado').count()
                context['total_espera'] = inscricoes_ida.filter(status_ida='lista_espera').count()
            elif trecho == 'volta':
                context['inscricoes'] = inscricoes_volta
                context['total'] = inscricoes_volta.count()
                context['total_confirmados'] = inscricoes_volta.filter(status_volta='confirmado').count()
                context['total_espera'] = inscricoes_volta.filter(status_volta='lista_espera').count()
            else:
                context['inscricoes_ida'] = inscricoes_ida
                context['inscricoes_volta'] = inscricoes_volta
                context['total_ida'] = inscricoes_ida.count()
                context['total_volta'] = inscricoes_volta.count()

            return render(request, 'admin_panel/lista_print_multi.html', context)

        # XLSX export
        from core.pdf_utils import gerar_xlsx_lista_passageiros
        return gerar_xlsx_lista_passageiros(trecho)


class GerarDownloadTokenView(AdminRequiredMixin, View):
    """API para gerar token tempor?rio assinado para download no aplicativo Android."""

    def get(self, request):
        trecho = request.GET.get('trecho', 'ambos')
        formato = request.GET.get('formato', 'xlsx')
        if trecho not in ('ida', 'volta', 'ambos'):
            trecho = 'ambos'
        if formato not in ('xlsx', 'pdf', 'print', 'csv'):
            formato = 'xlsx'

        from django.core.signing import TimestampSigner
        from django.http import JsonResponse
        from django.utils import timezone

        signer = TimestampSigner(salt='nimbus-export-download')
        payload = f"{request.user.id}:{trecho}:{formato}"
        token = signer.sign(payload)

        data_str = timezone.localdate().strftime('%Y-%m-%d')
        ext = 'pdf' if formato in ('pdf', 'print') else ('xlsx' if formato == 'xlsx' else 'csv')
        filename = f"lista_{trecho}_{data_str}.{ext}"

        # http:// aciona launchIntent -> Intent.ACTION_VIEW na Bridge do Capacitor
        # abrindo o Chrome/navegador padr?o que baixa diretamente no armazenamento local
        host = request.get_host()
        external_url = f"http://{host}/admin-painel/download-token/{token}/"
        direct_url = f"/admin-painel/exportar-xlsx/?trecho={trecho}&formato={formato}"

        return JsonResponse({
            'success': True,
            'token': token,
            'filename': filename,
            'external_url': external_url,
            'direct_url': direct_url,
        })


class DownloadArquivoTokenView(View):
    """
    Consome o token assinado gerado pelo app e entrega o arquivo para download.
    N?o requer sess?o HTTP porque o token criptogr?fico valida a autoriza??o.
    """

    def get(self, request, token):
        from django.core.signing import TimestampSigner, BadSignature, SignatureExpired
        from django.http import HttpResponse
        from django.contrib.auth.models import User
        from accounts.models import Perfil

        signer = TimestampSigner(salt='nimbus-export-download')
        try:
            value = signer.unsign(token, max_age=120)
        except (BadSignature, SignatureExpired):
            return HttpResponse(
                "Link de download expirado ou inv?lido. Por favor, solicite o download novamente no aplicativo.",
                status=403
            )

        try:
            user_id_str, trecho, formato = value.split(':')
            user_id = int(user_id_str)
            user = User.objects.get(id=user_id, is_active=True)
            if not hasattr(user, 'perfil') or user.perfil.role != Perfil.Role.ADMIN:
                return HttpResponse("Acesso negado: usu?rio n?o ? administrador.", status=403)
        except Exception:
            return HttpResponse("Token de download inv?lido.", status=400)

        if formato in ('pdf', 'print'):
            from core.pdf_utils import gerar_pdf_lista_passageiros
            return gerar_pdf_lista_passageiros(trecho)
        elif formato == 'xlsx':
            from core.pdf_utils import gerar_xlsx_lista_passageiros
            return gerar_xlsx_lista_passageiros(trecho)
        elif formato == 'csv':
            from core.pdf_utils import gerar_csv_lista_passageiros
            return gerar_csv_lista_passageiros(trecho)

        return HttpResponse("Formato inv?lido.", status=400)


class AdminActivityLogView(AdminRequiredMixin, View):
    """GET: lista logs de atividade com filtros por pessoa, tipo e período."""

    def get(self, request):
        from .models import ActivityLog

        query = request.GET.get('q', '').strip()
        tipo = request.GET.get('tipo', '')
        periodo = request.GET.get('periodo', '7')  # dias

        qs = ActivityLog.objects.select_related('perfil').all()

        if query:
            qs = qs.filter(
                Q(perfil__nome_civil__icontains=query) |
                Q(descricao__icontains=query)
            )
        if tipo:
            qs = qs.filter(tipo=tipo)
        if periodo:
            try:
                dias = int(periodo)
                cutoff = timezone.now() - __import__('datetime').timedelta(days=dias)
                qs = qs.filter(timestamp__gte=cutoff)
            except (ValueError, TypeError):
                pass

        logs = qs[:200]

        tipos_choices = ActivityLog.Tipo.choices

        return render(request, 'admin_panel/activity_log.html', {
            'logs': logs,
            'query': query,
            'tipo_filtro': tipo,
            'periodo': periodo,
            'tipos_choices': tipos_choices,
            'show_navbar': True,
            'active_tab': 'admin',
        })


class AdminHistoricoViagensGlobalView(AdminRequiredMixin, View):
    """GET: histórico de viagens realizadas com estatísticas."""

    def get(self, request):
        from .models import ViagemSemanal

        viagens = ViagemSemanal.objects.all()[:50]

        return render(request, 'admin_panel/historico_viagens_global.html', {
            'viagens': viagens,
            'show_navbar': True,
            'active_tab': 'admin',
        })


class AdminRelatorioView(AdminRequiredMixin, View):
    """GET: form para gerar relatório. POST: gera PDF e salva."""

    def get(self, request):
        from .models import RelatorioGerado

        relatorios = RelatorioGerado.objects.all()[:20]
        return render(request, 'admin_panel/relatorios.html', {
            'relatorios': relatorios,
            'show_navbar': True,
            'active_tab': 'admin',
        })

    def post(self, request):
        from .models import ViagemSemanal, RelatorioGerado
        from accounts.models import Perfil
        from core.models import Inscricao
        from attendance.models import Chamada
        from django.db.models import Count, Avg
        import os
        import uuid
        from datetime import date

        inicio_str = request.POST.get('periodo_inicio', '')
        fim_str = request.POST.get('periodo_fim', '')

        try:
            inicio = date.fromisoformat(inicio_str)
            fim = date.fromisoformat(fim_str)
        except (ValueError, TypeError):
            messages.error(request, 'Período inválido.')
            return redirect('admin_panel:admin_relatorios')

        # Dados para o relatório
        viagens = ViagemSemanal.objects.filter(data__gte=inicio, data__lte=fim)
        total_viagens = viagens.count()
        total_passageiros_transportados = sum(v.total_presentes for v in viagens)
        media_por_viagem = total_passageiros_transportados / total_viagens if total_viagens else 0

        viagens_ida = viagens.filter(trecho='ida')
        viagens_volta = viagens.filter(trecho='volta')
        media_ida = sum(v.total_presentes for v in viagens_ida) / viagens_ida.count() if viagens_ida.count() else 0
        media_volta = sum(v.total_presentes for v in viagens_volta) / viagens_volta.count() if viagens_volta.count() else 0

        # Alunos cadastrados no período
        total_cadastrados = Perfil.objects.filter(
            status_analise__in=['aprovado', 'aprovado_prov']
        ).count()

        # Frequência por instituição
        freq_instituicao = (
            Chamada.objects.filter(presente=True, consolidada=True, timestamp__date__gte=inicio, timestamp__date__lte=fim)
            .values('perfil__instituicao')
            .annotate(total=Count('id'))
            .order_by('-total')[:10]
        )

        # Alunos recorrentes (>=3 presenças no período)
        recorrentes = (
            Chamada.objects.filter(presente=True, consolidada=True, timestamp__date__gte=inicio, timestamp__date__lte=fim)
            .values('perfil')
            .annotate(total=Count('id'))
            .filter(total__gte=3)
            .count()
        )

        # Total cancelamentos
        total_cancelamentos = sum(v.total_cancelados for v in viagens)

        # Gerar PDF
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER

        # Garantir diretório
        relatorio_dir = settings.BASE_DIR / 'data' / 'uploads' / 'relatorios'
        os.makedirs(relatorio_dir, exist_ok=True)

        filename = f'relatorio_{uuid.uuid4().hex[:8]}.pdf'
        filepath = relatorio_dir / filename

        doc = SimpleDocTemplate(str(filepath), pagesize=A4,
                                leftMargin=2*cm, rightMargin=2*cm,
                                topMargin=2*cm, bottomMargin=2*cm)

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle('Title2', parent=styles['Title'], fontSize=16, spaceAfter=20)
        subtitle_style = ParagraphStyle('Subtitle', parent=styles['Normal'], fontSize=11, textColor=colors.grey, spaceAfter=12)
        heading_style = ParagraphStyle('Heading', parent=styles['Heading2'], fontSize=13, spaceBefore=16, spaceAfter=8)
        body_style = styles['Normal']

        elements = []

        elements.append(Paragraph('Relatório de Transporte Universitário', title_style))
        elements.append(Paragraph(f'Período: {inicio.strftime("%d/%m/%Y")} a {fim.strftime("%d/%m/%Y")}', subtitle_style))
        elements.append(Paragraph('Sistema Nimbus — Transporte Universitário', subtitle_style))
        elements.append(Spacer(1, 0.5*cm))

        # Resumo geral
        elements.append(Paragraph('Resumo Geral', heading_style))
        data_table = [
            ['Métrica', 'Valor'],
            ['Total de viagens realizadas', str(total_viagens)],
            ['Total de passageiros transportados', str(total_passageiros_transportados)],
            ['Média de passageiros por viagem', f'{media_por_viagem:.1f}'],
            ['Média por viagem (IDA)', f'{media_ida:.1f}'],
            ['Média por viagem (VOLTA)', f'{media_volta:.1f}'],
            ['Total de alunos cadastrados', str(total_cadastrados)],
            ['Alunos com uso recorrente (≥3 viagens)', str(recorrentes)],
            ['Total de cancelamentos no período', str(total_cancelamentos)],
        ]
        table = Table(data_table, colWidths=[10*cm, 5*cm])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#10B981')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ALIGN', (1, 0), (1, -1), 'CENTER'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F9FAFB')]),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 0.5*cm))

        # Frequência por instituição
        if freq_instituicao:
            elements.append(Paragraph('Frequência por Instituição', heading_style))
            inst_data = [['Instituição', 'Presenças']]
            for item in freq_instituicao:
                inst_data.append([item['perfil__instituicao'] or 'Não informado', str(item['total'])])
            inst_table = Table(inst_data, colWidths=[10*cm, 5*cm])
            inst_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3B82F6')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('ALIGN', (1, 0), (1, -1), 'CENTER'),
            ]))
            elements.append(inst_table)

        elements.append(Spacer(1, 1*cm))
        elements.append(Paragraph(
            f'Relatório gerado automaticamente pelo Sistema Nimbus em {timezone.localtime().strftime("%d/%m/%Y %H:%M")}.',
            ParagraphStyle('Footer', parent=body_style, fontSize=8, textColor=colors.grey, alignment=TA_CENTER)
        ))

        doc.build(elements)

        # Salvar referência
        titulo = f'Relatório {inicio.strftime("%d/%m/%Y")} — {fim.strftime("%d/%m/%Y")}'
        RelatorioGerado.objects.create(
            titulo=titulo,
            periodo_inicio=inicio,
            periodo_fim=fim,
            arquivo=filename,
            gerado_por=request.user.perfil,
        )

        messages.success(request, f'Relatório gerado com sucesso!')
        return redirect('admin_panel:admin_relatorios')


class AdminDownloadRelatorioView(AdminRequiredMixin, View):
    """GET: serve PDF de relatório gerado."""

    def get(self, request, relatorio_id):
        from .models import RelatorioGerado
        from django.http import FileResponse, Http404

        relatorio = get_object_or_404(RelatorioGerado, pk=relatorio_id)
        filepath = settings.BASE_DIR / 'data' / 'uploads' / 'relatorios' / relatorio.arquivo

        if not filepath.is_file():
            raise Http404

        return FileResponse(
            open(filepath, 'rb'),
            content_type='application/pdf',
            as_attachment=True,
            filename=f'{relatorio.titulo}.pdf',
        )


class AdminContasExclusaoView(AdminRequiredMixin, View):
    """GET: lista contas com exclusão pendente. POST: ações (deletar, recuperar)."""

    def get(self, request):
        from datetime import timedelta

        pendentes = Perfil.objects.filter(
            exclusao_solicitada_em__isnull=False
        ).select_related('user').order_by('exclusao_solicitada_em')

        now = timezone.now()
        contas = []
        for p in pendentes:
            dias_restantes = 30 - (now - p.exclusao_solicitada_em).days
            contas.append({
                'perfil': p,
                'dias_restantes': max(0, dias_restantes),
                'solicitado_em': p.exclusao_solicitada_em,
                'motivo': p.exclusao_motivo,
                'email': p.user.email,
                'expirado': dias_restantes <= 0,
            })

        return render(request, 'admin_panel/contas_exclusao.html', {
            'contas': contas,
            'show_navbar': True,
            'active_tab': 'admin',
        })

    def post(self, request):
        action = request.POST.get('action', '')
        perfil_id = request.POST.get('perfil_id', '')

        if not perfil_id:
            return redirect('admin_panel:admin_contas_exclusao')

        perfil = get_object_or_404(Perfil, pk=perfil_id)

        if action == 'recuperar':
            perfil.exclusao_solicitada_em = None
            perfil.exclusao_motivo = ''
            perfil.save(update_fields=['exclusao_solicitada_em', 'exclusao_motivo', 'updated_at'])
            perfil.user.is_active = True
            perfil.user.save(update_fields=['is_active'])
            AuditLog.objects.create(
                executor=request.user.perfil,
                acao=AuditLog.Acao.CONFIG_ALTERADA,
                descricao=f'Conta de {perfil.nome_completo} ({perfil.user.email}) recuperada pelo admin.',
                alvo_perfil=perfil,
            )
            messages.success(request, f'Conta de {perfil.nome_completo} recuperada.')

        elif action == 'deletar':
            nome = perfil.nome_completo
            email = perfil.user.email
            # Delete files
            import os
            if perfil.rg_url:
                filepath = settings.UPLOAD_DIR / perfil.rg_url
                if os.path.isfile(filepath):
                    os.remove(filepath)
            if perfil.matricula_url:
                filepath = settings.UPLOAD_DIR / perfil.matricula_url
                if os.path.isfile(filepath):
                    os.remove(filepath)
            # Delete inscricoes
            Inscricao.objects.filter(perfil=perfil).delete()
            # Log before delete
            AuditLog.objects.create(
                executor=request.user.perfil,
                acao=AuditLog.Acao.CADASTRO_DELETADO,
                descricao=f'Conta de {nome} ({email}) deletada permanentemente pelo admin (exclusão pendente).',
                alvo_perfil=None,
            )
            perfil.user.delete()
            messages.success(request, f'Conta de {nome} deletada permanentemente.')

        return redirect('admin_panel:admin_contas_exclusao')


class AdminEmailsView(AdminRequiredMixin, View):
    """GET: lista todos os emails registrados no sistema com status detalhado."""

    def get(self, request):
        from django.contrib.auth.models import User
        from attendance.models import Chamada
        from datetime import timedelta

        query = request.GET.get('q', '').strip()
        filtro = request.GET.get('filtro', 'todos')

        users = User.objects.select_related('perfil').order_by('-date_joined')

        if query:
            users = users.filter(
                Q(email__icontains=query) |
                Q(perfil__nome_civil__icontains=query)
            )

        now = timezone.now()
        trinta_dias = now - timedelta(days=30)

        entries = []
        for user in users[:200]:
            perfil = getattr(user, 'perfil', None)

            # Status detalhado
            if not user.is_active:
                if perfil and perfil.exclusao_solicitada_em:
                    status = 'exclusao_pendente'
                    status_label = 'Exclusão pendente'
                    status_color = '#EF4444'
                else:
                    status = 'email_nao_confirmado'
                    status_label = 'Email não confirmado'
                    status_color = '#F59E0B'
            elif not perfil:
                status = 'sem_perfil'
                status_label = 'Sem perfil'
                status_color = '#71717A'
            else:
                status = perfil.status_analise
                status_label = perfil.get_status_analise_display()
                if status == 'aprovado':
                    status_color = '#10B981'
                elif status == 'pendente':
                    status_color = '#FBBF24'
                elif status == 'reprovado':
                    status_color = '#EF4444'
                elif status == 'aprovado_prov':
                    status_color = '#06B6D4'
                else:
                    status_color = '#71717A'

            # Última viagem
            ultima_viagem = None
            inativo = False
            total_viagens = 0
            viagens_recentes = 0
            if perfil:
                last = Chamada.objects.filter(
                    perfil=perfil, presente=True, consolidada=True
                ).order_by('-timestamp').values_list('timestamp', flat=True).first()
                if last:
                    ultima_viagem = last
                    inativo = (now - last).days > 30
                total_viagens = Chamada.objects.filter(
                    perfil=perfil, presente=True, consolidada=True
                ).count()
                viagens_recentes = Chamada.objects.filter(
                    perfil=perfil, presente=True, consolidada=True, timestamp__gte=trinta_dias
                ).count()

            # Filtro
            if filtro == 'email_nao_confirmado' and status != 'email_nao_confirmado':
                continue
            elif filtro == 'inativos' and not inativo:
                continue
            elif filtro == 'aprovados' and status != 'aprovado':
                continue
            elif filtro == 'pendentes' and status != 'pendente':
                continue
            elif filtro == 'incompleto' and status not in ('incompleto', 'sem_perfil'):
                continue

            entries.append({
                'user': user,
                'perfil': perfil,
                'status': status,
                'status_label': status_label,
                'status_color': status_color,
                'ultima_viagem': ultima_viagem,
                'inativo': inativo,
                'total_viagens': total_viagens,
                'viagens_recentes': viagens_recentes,
            })

        return render(request, 'admin_panel/emails.html', {
            'entries': entries,
            'query': query,
            'filtro': filtro,
            'show_navbar': True,
            'active_tab': 'admin',
        })


class AdminResendVerificationView(AdminRequiredMixin, View):
    """POST: reenvia email de verificação para um usuário com email não confirmado."""

    def post(self, request, user_id):
        from django.contrib.auth.models import User
        from accounts.models import EmailVerificationToken
        from accounts.services import send_html_email
        from django.conf import settings

        user = get_object_or_404(User, pk=user_id)

        if user.is_active:
            messages.error(request, 'Este usuário já tem email confirmado.')
            return redirect('admin_panel:admin_emails')

        # Invalidar tokens anteriores
        EmailVerificationToken.objects.filter(user=user, used=False).update(used=True)

        # Criar novo token e enviar
        token = EmailVerificationToken.objects.create(user=user)
        verify_url = f'{settings.SITE_URL}/conta/verificar-email/{token.token}/'

        plain_text = (
            f'Olá! Confirme seu cadastro no Nimbus clicando no link abaixo:\n\n'
            f'{verify_url}\n\n'
            f'Este link expira em 24 horas.\n\n'
            f'Se você não criou esta conta, ignore este e-mail.'
        )
        send_html_email(
            subject='Nimbus — Verifique seu e-mail',
            template_name='emails/verification.html',
            context={'verify_url': verify_url, 'user_email': user.email},
            recipient_list=[user.email],
            plain_text=plain_text,
        )

        messages.success(request, f'Email de verificação reenviado para {user.email}.')
        return redirect('admin_panel:admin_emails')


class AdminNudgeIncompleteView(AdminRequiredMixin, View):
    """POST: envia email lembrando usuários que confirmaram email mas não completaram o cadastro."""

    def post(self, request):
        from django.contrib.auth.models import User
        from accounts.models import Perfil
        from accounts.services import send_html_email
        from django.conf import settings

        user_id = request.POST.get('user_id')

        if user_id:
            # Individual
            user = get_object_or_404(User, pk=user_id, is_active=True)
            perfil = getattr(user, 'perfil', None)
            if perfil and perfil.status_analise not in ('incompleto',):
                messages.error(request, 'Este usuário já completou o cadastro.')
                return redirect('admin_panel:admin_emails')
            self._send_nudge(user, settings)
            messages.success(request, f'Lembrete enviado para {user.email}.')
        else:
            # Em massa — todos com perfil incompleto ou sem perfil
            from django.db.models import Q
            users = User.objects.filter(
                is_active=True,
            ).filter(
                Q(perfil__status_analise='incompleto') | Q(perfil__isnull=True)
            ).select_related('perfil')
            count = 0
            for user in users:
                self._send_nudge(user, settings)
                count += 1
            messages.success(request, f'Lembrete enviado para {count} usuário(s).')

        return redirect('admin_panel:admin_emails')

    def _send_nudge(self, user, settings):
        from accounts.services import send_html_email

        login_url = f'{settings.SITE_URL}/conta/login/'
        plain_text = (
            f'Olá!\n\n'
            f'Vimos que você confirmou seu e-mail no Nimbus, mas ainda não completou seu cadastro.\n\n'
            f'Para utilizar o transporte universitário, é necessário preencher seus dados e enviar os documentos.\n\n'
            f'Acesse o sistema e conclua seu cadastro: {login_url}\n\n'
            f'Se tiver dúvidas, entre em contato com a Comissão Universitária.'
        )
        send_html_email(
            subject='Nimbus — Complete seu cadastro',
            template_name='emails/nudge_incomplete.html',
            context={
                'login_url': login_url,
                'user_email': user.email,
            },
            recipient_list=[user.email],
            plain_text=plain_text,
        )


class AdminFAQView(AdminRequiredMixin, View):
    """GET: lista FAQs. POST: cria novo tópico."""

    def get(self, request):
        from core.models import FAQ
        faqs = FAQ.objects.all()
        return render(request, 'admin_panel/faqs.html', {
            'faqs': faqs,
            'show_navbar': True,
            'active_tab': 'admin',
        })

    def post(self, request):
        from core.models import FAQ
        titulo = request.POST.get('titulo', '').strip()
        conteudo = request.POST.get('conteudo', '').strip()

        if not titulo or not conteudo:
            messages.error(request, 'Título e conteúdo são obrigatórios.')
            return redirect('admin_panel:admin_faqs')

        FAQ.objects.create(
            titulo=titulo,
            conteudo=conteudo,
            ordem=FAQ.objects.count(),
        )
        messages.success(request, f'Tópico "{titulo}" criado.')
        return redirect('admin_panel:admin_faqs')


class AdminEditarFAQView(AdminRequiredMixin, View):
    """GET: form edição. POST: salva."""

    def get(self, request, faq_id):
        from core.models import FAQ
        faq = get_object_or_404(FAQ, pk=faq_id)
        return render(request, 'admin_panel/editar_faq.html', {
            'faq': faq,
            'show_navbar': True,
            'active_tab': 'admin',
        })

    def post(self, request, faq_id):
        from core.models import FAQ
        faq = get_object_or_404(FAQ, pk=faq_id)

        titulo = request.POST.get('titulo', '').strip()
        conteudo = request.POST.get('conteudo', '').strip()
        ativo = request.POST.get('ativo') == 'on'

        if not titulo or not conteudo:
            messages.error(request, 'Título e conteúdo são obrigatórios.')
            return redirect('admin_panel:admin_editar_faq', faq_id=faq.pk)

        faq.titulo = titulo
        faq.conteudo = conteudo
        faq.ativo = ativo
        faq.save()
        messages.success(request, f'Tópico "{titulo}" atualizado.')
        return redirect('admin_panel:admin_faqs')


class AdminDeletarFAQView(AdminRequiredMixin, View):
    """POST: deleta FAQ."""

    def post(self, request, faq_id):
        from core.models import FAQ
        faq = get_object_or_404(FAQ, pk=faq_id)
        titulo = faq.titulo
        faq.delete()
        messages.success(request, f'Tópico "{titulo}" excluído.')
        return redirect('admin_panel:admin_faqs')


class AdminReordenarFAQsView(AdminRequiredMixin, View):
    """POST: reordena FAQs via JSON body."""

    def post(self, request):
        from core.models import FAQ
        try:
            data = json.loads(request.body)
            for idx, faq_id in enumerate(data.get('order', [])):
                FAQ.objects.filter(pk=faq_id).update(ordem=idx)
        except (json.JSONDecodeError, TypeError):
            pass
        return JsonResponse({'ok': True})


class MotivosRejeicaoView(AdminRequiredMixin, View):
    """GET: lista motivos de rejeição. POST: cria novo motivo."""

    def get(self, request):
        from .models import MotivoRejeicao
        motivos = MotivoRejeicao.objects.all()
        return render(request, 'admin_panel/motivos_rejeicao.html', {
            'motivos': motivos,
            'show_navbar': True,
            'active_tab': 'admin',
        })

    def post(self, request):
        from .models import MotivoRejeicao
        texto = request.POST.get('texto', '').strip()

        if not texto:
            messages.error(request, 'O texto do motivo é obrigatório.')
            return redirect('admin_panel:admin_motivos_rejeicao')

        MotivoRejeicao.objects.create(
            texto=texto,
            ordem=MotivoRejeicao.objects.count(),
        )
        messages.success(request, f'Motivo "{texto}" criado.')
        return redirect('admin_panel:admin_motivos_rejeicao')


class EditarMotivoRejeicaoView(AdminRequiredMixin, View):
    """POST: edita texto do motivo."""

    def post(self, request, motivo_id):
        from .models import MotivoRejeicao
        motivo = get_object_or_404(MotivoRejeicao, pk=motivo_id)
        texto = request.POST.get('texto', '').strip()

        if not texto:
            messages.error(request, 'O texto não pode estar vazio.')
            return redirect('admin_panel:admin_motivos_rejeicao')

        motivo.texto = texto
        motivo.save(update_fields=['texto'])
        messages.success(request, f'Motivo atualizado.')
        return redirect('admin_panel:admin_motivos_rejeicao')


class ToggleMotivoRejeicaoView(AdminRequiredMixin, View):
    """POST: ativa/desativa motivo."""

    def post(self, request, motivo_id):
        from .models import MotivoRejeicao
        motivo = get_object_or_404(MotivoRejeicao, pk=motivo_id)
        motivo.ativo = not motivo.ativo
        motivo.save(update_fields=['ativo'])
        status = 'ativado' if motivo.ativo else 'desativado'
        messages.success(request, f'Motivo "{motivo.texto}" {status}.')
        return redirect('admin_panel:admin_motivos_rejeicao')


class DeletarMotivoRejeicaoView(AdminRequiredMixin, View):
    """POST: deleta motivo permanentemente."""

    def post(self, request, motivo_id):
        from .models import MotivoRejeicao
        motivo = get_object_or_404(MotivoRejeicao, pk=motivo_id)
        texto = motivo.texto
        motivo.delete()
        messages.success(request, f'Motivo "{texto}" removido.')
        return redirect('admin_panel:admin_motivos_rejeicao')
