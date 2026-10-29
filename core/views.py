from django.shortcuts import render, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.http import HttpResponseForbidden, JsonResponse
from django.views import View
from django.utils import timezone
from django.db import transaction, OperationalError
from django.db.models import Count, Q
import time

from accounts.models import Perfil
from .models import ConfiguracaoOnibus, PontoEmbarque, Inscricao, Instituicao, Curso, FAQ
from .services import TimeWindowEngine, QueueService, ManagementWindowEngine
from attendance.services import PunishmentEngine


class DashboardView(LoginRequiredMixin, View):
    """Tela principal — painel de status + inscrição."""

    def get(self, request):
        perfil = request.user.perfil
        config = ConfiguracaoOnibus.load()
        inscricao = Inscricao.objects.filter(perfil=perfil).first()
        janela_aberta = TimeWindowEngine.is_open(config=config)

        # Punishment check
        is_punido = PunishmentEngine.is_punido(perfil)
        punicao = PunishmentEngine.get_punicao_ativa(perfil) if is_punido else None

        # Contadores (1 query agregada)
        counts = Inscricao.objects.aggregate(
            confirmados_ida=Count('id', filter=Q(status_ida='confirmado')),
            confirmados_volta=Count('id', filter=Q(status_volta='confirmado')),
            espera_ida=Count('id', filter=Q(status_ida='lista_espera')),
            espera_volta=Count('id', filter=Q(status_volta='lista_espera')),
        )
        confirmados_ida = counts['confirmados_ida']
        confirmados_volta = counts['confirmados_volta']
        espera_ida = counts['espera_ida']
        espera_volta = counts['espera_volta']

        # Posição na fila
        pos_ida = pos_volta = 0
        pos_geral_ida = pos_geral_volta = 0
        if inscricao:
            if inscricao.status_ida == 'lista_espera':
                pos_ida = QueueService.get_wait_position(inscricao, 'ida')
            elif inscricao.status_ida == 'confirmado' and inscricao.ordem_chegada_ida:
                pos_geral_ida = Inscricao.objects.filter(
                    status_ida='confirmado',
                    ordem_chegada_ida__lt=inscricao.ordem_chegada_ida
                ).count() + 1
            if inscricao.status_volta == 'lista_espera':
                pos_volta = QueueService.get_wait_position(inscricao, 'volta')
            elif inscricao.status_volta == 'confirmado' and inscricao.ordem_chegada_volta:
                pos_geral_volta = Inscricao.objects.filter(
                    status_volta='confirmado',
                    ordem_chegada_volta__lt=inscricao.ordem_chegada_volta
                ).count() + 1

        # Countdown
        seconds_until = TimeWindowEngine.seconds_until_next(config=config) if not janela_aberta else None
        opening_timestamp = TimeWindowEngine.next_opening_timestamp(config=config) if not janela_aberta else None

        # Pre-format countdown for server-side rendering
        seconds_until_display = ''
        current_time_display = ''
        if seconds_until:
            h = seconds_until // 3600
            m = (seconds_until % 3600) // 60
            s = seconds_until % 60
            seconds_until_display = f'{h:02d}:{m:02d}:{s:02d}'
            now = timezone.localtime()
            current_time_display = now.strftime('%H:%M')

        # Management window (can change point / cancel) — per-trecho
        can_manage_ida = ManagementWindowEngine.can_manage_ida(config=config) if inscricao and inscricao.status_ida in ('confirmado', 'lista_espera') else False
        can_manage_volta = ManagementWindowEngine.can_manage_volta(config=config) if inscricao and inscricao.status_volta in ('confirmado', 'lista_espera') else False
        can_manage = can_manage_ida or can_manage_volta

        # Admin: count pending registrations
        pendentes_count = 0
        if perfil.role == 'admin':
            pendentes_count = Perfil.objects.filter(status_analise='pendente').count()

        # Informes não lidos pelo usuário
        from informes.models import Informe, InformeRead
        informes_ativos = Informe.objects.filter(ativo=True).order_by('-publicado_em')[:5]
        lidos_ids = set(
            InformeRead.objects.filter(perfil=perfil, informe__ativo=True).values_list('informe_id', flat=True)
        )
        informes_recentes = [i for i in informes_ativos if i.pk not in lidos_ids]

        # Promoção recente (últimas 24h)
        foi_promovido = False
        if inscricao and inscricao.promovido_em:
            from datetime import timedelta as td
            if timezone.now() - inscricao.promovido_em < td(hours=24):
                foi_promovido = True

        # Viagem hoje
        viagem_hoje_ida = False
        viagem_hoje_volta = False
        horario_viagem_ida = None
        horario_viagem_volta = None
        if config and inscricao:
            now = timezone.localtime()
            if inscricao.status_ida == 'confirmado' and now.isoweekday() == config.dia_viagem_ida:
                from datetime import datetime as dt, timedelta as td2
                partida = dt.combine(now.date(), config.horario_ida)
                partida = timezone.make_aware(partida, timezone.get_current_timezone())
                if td2(0) < (partida - now) < td2(hours=12):
                    viagem_hoje_ida = True
                    horario_viagem_ida = config.horario_ida
            if inscricao.status_volta == 'confirmado' and now.isoweekday() == config.dia_viagem_volta:
                from datetime import datetime as dt, timedelta as td2
                partida = dt.combine(now.date(), config.horario_volta)
                partida = timezone.make_aware(partida, timezone.get_current_timezone())
                if td2(0) < (partida - now) < td2(hours=12):
                    viagem_hoje_volta = True
                    horario_viagem_volta = config.horario_volta

        # Alerta lotação (admin)
        alerta_lotacao_ida = False
        alerta_lotacao_volta = False
        if perfil.role == 'admin' and config and config.capacidade:
            if confirmados_ida >= config.capacidade * 0.9:
                alerta_lotacao_ida = True
            if confirmados_volta >= config.capacidade * 0.9:
                alerta_lotacao_volta = True

        context = {
            'perfil': perfil,
            'config': config,
            'inscricao': inscricao,
            'janela_aberta': janela_aberta,
            'can_manage': can_manage,
            'can_manage_ida': can_manage_ida,
            'can_manage_volta': can_manage_volta,
            'is_punido': is_punido,
            'punicao': punicao,
            'pendentes_count': pendentes_count,
            'confirmados_ida': confirmados_ida,
            'confirmados_volta': confirmados_volta,
            'espera_ida': espera_ida,
            'espera_volta': espera_volta,
            'pos_ida': pos_ida,
            'pos_volta': pos_volta,
            'pos_geral_ida': pos_geral_ida,
            'pos_geral_volta': pos_geral_volta,
            'capacidade': config.capacidade if config else 0,
            'seconds_until': seconds_until,
            'seconds_until_display': seconds_until_display,
            'current_time_display': current_time_display,
            'opening_timestamp': opening_timestamp,
            'pontos_ida': PontoEmbarque.ativos_ida(),
            'pontos_volta': PontoEmbarque.ativos_volta(),
            'foi_promovido': foi_promovido,
            'viagem_hoje_ida': viagem_hoje_ida,
            'viagem_hoje_volta': viagem_hoje_volta,
            'horario_viagem_ida': horario_viagem_ida,
            'horario_viagem_volta': horario_viagem_volta,
            'alerta_lotacao_ida': alerta_lotacao_ida,
            'alerta_lotacao_volta': alerta_lotacao_volta,
            'informes_nao_lidos': informes_recentes,
            'modo_ferias': config.modo_ferias if config else False,
            'ferias_retorno': config.ferias_retorno if config else None,
            'show_navbar': True,
            'active_tab': 'ticket',
        }
        return render(request, 'core/dashboard.html', context)


class InscricaoView(LoginRequiredMixin, View):
    """Cria ou modifica inscrição."""

    MAX_RETRIES = 3

    def post(self, request):
        """Wrapper com retry para lidar com SQLite database locked."""
        for attempt in range(self.MAX_RETRIES):
            try:
                return self._do_inscricao(request)
            except OperationalError as e:
                if 'database is locked' in str(e) and attempt < self.MAX_RETRIES - 1:
                    time.sleep(0.1 * (attempt + 1))  # 100ms, 200ms backoff
                    continue
                raise

    @transaction.atomic
    def _do_inscricao(self, request):
        perfil = request.user.perfil

        # Defense in depth: only approved students can subscribe
        if perfil.status_analise not in ('aprovado', 'aprovado_prov'):
            messages.error(request, 'Apenas alunos com cadastro aprovado podem se inscrever.')
            return redirect('dashboard')

        # Role 'chamada' (só chamada) não pode se inscrever
        if perfil.role == 'chamada':
            messages.error(request, 'Seu papel é apenas fazer chamada. Você não pode se inscrever na viagem.')
            return redirect('dashboard')

        # Punishment check — block inscriptions for punished students
        if PunishmentEngine.is_punido(perfil):
            messages.error(request, 'Você está temporariamente bloqueado por faltas.')
            return redirect('dashboard')

        # Allow if inscription window is open OR if management window allows changes
        inscricao_existente = Inscricao.objects.filter(perfil=perfil).exists()
        janela_aberta = TimeWindowEngine.is_open()
        if not janela_aberta and not (inscricao_existente and (ManagementWindowEngine.can_manage_ida() or ManagementWindowEngine.can_manage_volta())):
            messages.error(request, 'Inscrições fechadas.')
            return redirect('dashboard')

        ponto_ida_id = request.POST.get('ponto_ida') or None
        ponto_volta_id = request.POST.get('ponto_volta') or None

        # Block per-trecho changes during blackout (only when window is closed)
        if not janela_aberta and inscricao_existente:
            old_inscricao = Inscricao.objects.filter(perfil=perfil).first()
            if old_inscricao:
                if not ManagementWindowEngine.can_manage_ida():
                    # Can't change IDA — force keep current
                    ponto_ida_id = str(old_inscricao.ponto_ida_id) if old_inscricao.ponto_ida_id else None
                if not ManagementWindowEngine.can_manage_volta():
                    # Can't change VOLTA — force keep current
                    ponto_volta_id = str(old_inscricao.ponto_volta_id) if old_inscricao.ponto_volta_id else None

        # Se ambos vazios: cancelar tudo (manter registro com status cancelado)
        if not ponto_ida_id and not ponto_volta_id:
            inscricao = Inscricao.objects.select_for_update().filter(perfil=perfil).first()
            if inscricao:
                had_ida = inscricao.status_ida == 'confirmado'
                had_volta = inscricao.status_volta == 'confirmado'
                inscricao.status_ida = 'cancelado'
                inscricao.status_volta = 'cancelado'
                inscricao.save(update_fields=['status_ida', 'status_volta'])
                if had_ida:
                    QueueService.promote_next('ida')
                if had_volta:
                    QueueService.promote_next('volta')
            return redirect('dashboard')

        now = timezone.now()
        _was_cancelled_ida = False
        _was_cancelled_volta = False
        inscricao, created = Inscricao.objects.select_for_update().get_or_create(
            perfil=perfil,
            defaults={
                'ponto_ida_id': ponto_ida_id,
                'ponto_volta_id': ponto_volta_id,
                'ordem_chegada_ida': now if ponto_ida_id else None,
                'ordem_chegada_volta': now if ponto_volta_id else None,
            }
        )

        if not created:
            # Modificação de inscrição existente
            # Detectar se está voltando de um cancelamento (conquista 'Indeciso')
            _was_cancelled_ida = inscricao.status_ida == 'cancelado'
            _was_cancelled_volta = inscricao.status_volta == 'cancelado'

            # IDA
            if ponto_ida_id:
                if inscricao.status_ida == 'cancelado' or not inscricao.ponto_ida_id:
                    inscricao.ordem_chegada_ida = now
                inscricao.ponto_ida_id = ponto_ida_id
                inscricao.status_ida = ''  # will be assigned below
            else:
                if inscricao.status_ida in ('confirmado', 'lista_espera'):
                    was_confirmed = inscricao.status_ida == 'confirmado'
                    inscricao.status_ida = 'cancelado'
                    inscricao.save()
                    if was_confirmed:
                        QueueService.promote_next('ida')
                    inscricao.refresh_from_db()

            # VOLTA
            if ponto_volta_id:
                if inscricao.status_volta == 'cancelado' or not inscricao.ponto_volta_id:
                    inscricao.ordem_chegada_volta = now
                inscricao.ponto_volta_id = ponto_volta_id
                inscricao.status_volta = ''  # will be assigned below
            else:
                if inscricao.status_volta in ('confirmado', 'lista_espera'):
                    was_confirmed = inscricao.status_volta == 'confirmado'
                    inscricao.status_volta = 'cancelado'
                    inscricao.save()
                    if was_confirmed:
                        QueueService.promote_next('volta')
                    inscricao.refresh_from_db()

            inscricao.save()

        # Atribui status para trechos novos/reativados
        if inscricao.ponto_ida_id and inscricao.status_ida not in ('confirmado', 'lista_espera', 'cancelado'):
            QueueService.assign_status(inscricao, 'ida')
        if inscricao.ponto_volta_id and inscricao.status_volta not in ('confirmado', 'lista_espera', 'cancelado'):
            QueueService.assign_status(inscricao, 'volta')

        # Activity log
        from admin_panel.activity import log_activity
        log_activity('inscricao', f'{perfil.nome_completo} se inscreveu (IDA: {inscricao.status_ida}, VOLTA: {inscricao.status_volta})', perfil=perfil)

        # Gamificação: madrugador + timing
        from accounts.gamification import check_early_bird, check_inscription_timing, check_cancelou_e_voltou
        check_early_bird(perfil, inscricao)
        check_inscription_timing(perfil, inscricao)

        # Indeciso — cancelou e voltou na mesma semana
        if not created and (_was_cancelled_ida or _was_cancelled_volta):
            check_cancelou_e_voltou(perfil)

        # Alerta 90% lotação para admins via push
        config = ConfiguracaoOnibus.load()
        if config and config.capacidade:
            for t in ('ida', 'volta'):
                confirmados = Inscricao.objects.filter(**{f'status_{t}': 'confirmado'}).count()
                threshold = int(config.capacidade * 0.9)
                if confirmados == threshold:
                    # Exatamente no ponto de 90% — notifica
                    try:
                        from accounts.push import send_push_to_perfil
                        from accounts.models import Perfil as P
                        admins = P.objects.filter(role='admin', push_subscription__isnull=False)
                        for adm in admins:
                            send_push_to_perfil(adm, f'Lotação {t.upper()} em 90%', f'{confirmados}/{config.capacidade} confirmados.')
                    except Exception:
                        pass

        return redirect('dashboard')


class CancelTrechoView(LoginRequiredMixin, View):
    """Cancela um trecho específico — mantém registro com status 'cancelado'."""

    @transaction.atomic
    def post(self, request, trecho):
        perfil = request.user.perfil
        inscricao = Inscricao.objects.select_for_update().filter(perfil=perfil).first()
        if not inscricao:
            return redirect('dashboard')

        if trecho == 'ida':
            was_confirmed = inscricao.status_ida == 'confirmado'
            inscricao.status_ida = 'cancelado'
        elif trecho == 'volta':
            was_confirmed = inscricao.status_volta == 'confirmado'
            inscricao.status_volta = 'cancelado'
        else:
            return redirect('dashboard')

        # Salvar motivo opcional
        motivo = request.POST.get('motivo_cancelamento', '').strip()[:200]
        if motivo:
            inscricao.motivo_cancelamento = motivo

        inscricao.save()

        # Promove próximo
        if was_confirmed:
            QueueService.promote_next(trecho)

        return redirect('dashboard')


class StatusPanelFragment(LoginRequiredMixin, View):
    """Fragmento HTMX — painel de status atualizado."""

    def get(self, request):
        perfil = request.user.perfil
        config = ConfiguracaoOnibus.load()
        inscricao = Inscricao.objects.filter(perfil=perfil).first()
        janela_aberta = TimeWindowEngine.is_open()
        seconds_until = TimeWindowEngine.seconds_until_next() if not janela_aberta else None
        opening_timestamp = TimeWindowEngine.next_opening_timestamp() if not janela_aberta else None

        # Pre-format countdown for server-side rendering (avoids --:--:-- flash)
        seconds_until_display = ''
        current_time_display = ''
        if seconds_until:
            h = seconds_until // 3600
            m = (seconds_until % 3600) // 60
            s = seconds_until % 60
            seconds_until_display = f'{h:02d}:{m:02d}:{s:02d}'
            now = timezone.localtime()
            current_time_display = now.strftime('%H:%M')

        counts = Inscricao.objects.aggregate(
            confirmados_ida=Count('id', filter=Q(status_ida='confirmado')),
            confirmados_volta=Count('id', filter=Q(status_volta='confirmado')),
            espera_ida=Count('id', filter=Q(status_ida='lista_espera')),
            espera_volta=Count('id', filter=Q(status_volta='lista_espera')),
        )

        context = {
            'config': config,
            'inscricao': inscricao,
            'janela_aberta': janela_aberta,
            'confirmados_ida': counts['confirmados_ida'],
            'confirmados_volta': counts['confirmados_volta'],
            'espera_ida': counts['espera_ida'],
            'espera_volta': counts['espera_volta'],
            'capacidade': config.capacidade if config else 0,
            'pos_ida': QueueService.get_wait_position(inscricao, 'ida') if inscricao and inscricao.status_ida == 'lista_espera' else 0,
            'pos_volta': QueueService.get_wait_position(inscricao, 'volta') if inscricao and inscricao.status_volta == 'lista_espera' else 0,
            'pos_geral_ida': Inscricao.objects.filter(status_ida='confirmado', ordem_chegada_ida__lt=inscricao.ordem_chegada_ida).count() + 1 if inscricao and inscricao.status_ida == 'confirmado' and inscricao.ordem_chegada_ida else 0,
            'pos_geral_volta': Inscricao.objects.filter(status_volta='confirmado', ordem_chegada_volta__lt=inscricao.ordem_chegada_volta).count() + 1 if inscricao and inscricao.status_volta == 'confirmado' and inscricao.ordem_chegada_volta else 0,
            'seconds_until': seconds_until,
            'seconds_until_display': seconds_until_display,
            'current_time_display': current_time_display,
            'opening_timestamp': opening_timestamp,
            'pontos_ida': PontoEmbarque.ativos_ida(),
            'pontos_volta': PontoEmbarque.ativos_volta(),
            'can_manage': (ManagementWindowEngine.can_manage_ida() if inscricao and inscricao.status_ida in ('confirmado', 'lista_espera') else False) or (ManagementWindowEngine.can_manage_volta() if inscricao and inscricao.status_volta in ('confirmado', 'lista_espera') else False),
            'can_manage_ida': ManagementWindowEngine.can_manage_ida() if inscricao and inscricao.status_ida in ('confirmado', 'lista_espera') else False,
            'can_manage_volta': ManagementWindowEngine.can_manage_volta() if inscricao and inscricao.status_volta in ('confirmado', 'lista_espera') else False,
        }
        return render(request, 'core/partials/status_panel_with_modals.html', context)


class PassageirosView(LoginRequiredMixin, View):
    """Lista de passageiros (confirmados + lista de espera)."""

    def get(self, request):
        trecho = request.GET.get('trecho', 'ida')
        busca = request.GET.get('q', '')
        ponto_filter = request.GET.getlist('ponto')  # Suporta múltiplos: ?ponto=1&ponto=3
        perfil = request.user.perfil

        if trecho == 'volta':
            # Todos os passageiros (confirmados + espera) ordenados por ordem de chegada
            qs = Inscricao.objects.filter(
                status_volta__in=['confirmado', 'lista_espera']
            ).select_related('perfil', 'ponto_volta')
            if busca:
                qs = qs.filter(perfil__nome_civil__icontains=busca)
            if ponto_filter:
                qs = qs.filter(ponto_volta_id__in=ponto_filter)
            passageiros = qs.order_by('ordem_chegada_volta', 'id')
            pontos = PontoEmbarque.ativos_volta()

            # Stats
            total_confirmados = Inscricao.objects.filter(status_volta='confirmado').count()
            total_espera = Inscricao.objects.filter(status_volta='lista_espera').count()

            # Posição do usuário
            user_insc = Inscricao.objects.filter(perfil=perfil, status_volta__in=['confirmado', 'lista_espera']).first()
            if user_insc:
                user_ordem = user_insc.ordem_chegada_volta
                if user_ordem:
                    pos_geral = Inscricao.objects.filter(
                        status_volta__in=['confirmado', 'lista_espera'],
                        ordem_chegada_volta__lt=user_ordem
                    ).count() + 1
                else:
                    pos_geral = 0
                pos_espera = 0
                if user_insc.status_volta == 'lista_espera':
                    pos_espera = QueueService.get_wait_position(user_insc, 'volta')
            else:
                pos_geral = 0
                pos_espera = 0
        else:
            qs = Inscricao.objects.filter(
                status_ida__in=['confirmado', 'lista_espera']
            ).select_related('perfil', 'ponto_ida')
            if busca:
                qs = qs.filter(perfil__nome_civil__icontains=busca)
            if ponto_filter:
                qs = qs.filter(ponto_ida_id__in=ponto_filter)
            passageiros = qs.order_by('ordem_chegada_ida', 'id')
            pontos = PontoEmbarque.ativos_ida()

            # Stats
            total_confirmados = Inscricao.objects.filter(status_ida='confirmado').count()
            total_espera = Inscricao.objects.filter(status_ida='lista_espera').count()

            # Posição do usuário
            user_insc = Inscricao.objects.filter(perfil=perfil, status_ida__in=['confirmado', 'lista_espera']).first()
            if user_insc:
                user_ordem = user_insc.ordem_chegada_ida
                if user_ordem:
                    pos_geral = Inscricao.objects.filter(
                        status_ida__in=['confirmado', 'lista_espera'],
                        ordem_chegada_ida__lt=user_ordem
                    ).count() + 1
                else:
                    pos_geral = 0
                pos_espera = 0
                if user_insc.status_ida == 'lista_espera':
                    pos_espera = QueueService.get_wait_position(user_insc, 'ida')
            else:
                pos_geral = 0
                pos_espera = 0

        totals = Inscricao.objects.aggregate(
            total_ida=Count('id', filter=Q(status_ida__in=['confirmado', 'lista_espera'])),
            total_volta=Count('id', filter=Q(status_volta__in=['confirmado', 'lista_espera'])),
        )
        total_ida = totals['total_ida']
        total_volta = totals['total_volta']

        context = {
            'passageiros': passageiros,
            'trecho': trecho,
            'total_ida': total_ida,
            'total_volta': total_volta,
            'total_confirmados': total_confirmados,
            'total_espera': total_espera,
            'pos_geral': pos_geral,
            'pos_espera': pos_espera,
            'busca': busca,
            'pontos': pontos,
            'ponto_filter': ponto_filter,
            'user_perfil_id': perfil.pk,
            'is_admin': perfil.role == 'admin',
            'show_navbar': True,
            'active_tab': 'lista',
        }

        # Se request HTMX
        if request.headers.get('HX-Request'):
            # Stats only
            if request.GET.get('stats_only'):
                return render(request, 'core/partials/stats_bar.html', context)
            return render(request, 'core/partials/passenger_list.html', context)

        return render(request, 'core/passageiros.html', context)


class InstituicoesJSON(LoginRequiredMixin, View):
    """GET: retorna lista de instituições ativas como JSON."""

    def get(self, request):
        instituicoes = list(
            Instituicao.objects.filter(ativo=True).values('id', 'nome')
        )
        return JsonResponse({'instituicoes': instituicoes})


class CursosJSON(LoginRequiredMixin, View):
    """GET: retorna todos os cursos ativos como JSON."""

    def get(self, request):
        cursos = list(
            Curso.objects.filter(ativo=True).values_list('nome', flat=True)
        )
        return JsonResponse({'cursos': cursos})


class FAQView(View):
    """Página pública de FAQ — não requer login."""

    def get(self, request):
        faqs = FAQ.objects.filter(ativo=True)
        return render(request, 'core/faq.html', {
            'faqs': faqs,
            'show_navbar': request.user.is_authenticated,
        })
