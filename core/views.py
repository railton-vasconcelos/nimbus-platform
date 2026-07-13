from django.shortcuts import render, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponseForbidden, JsonResponse
from django.views import View
from django.utils import timezone
from django.db import transaction

from .models import ConfiguracaoOnibus, PontoEmbarque, Inscricao
from .services import TimeWindowEngine, QueueService


class DashboardView(LoginRequiredMixin, View):
    """Tela principal — painel de status + inscrição."""

    def get(self, request):
        perfil = request.user.perfil
        config = ConfiguracaoOnibus.load()
        inscricao = Inscricao.objects.filter(perfil=perfil).first()
        janela_aberta = TimeWindowEngine.is_open()

        # Contadores
        confirmados_ida = Inscricao.objects.filter(status_ida='confirmado').count()
        confirmados_volta = Inscricao.objects.filter(status_volta='confirmado').count()
        espera_ida = Inscricao.objects.filter(status_ida='lista_espera').count()
        espera_volta = Inscricao.objects.filter(status_volta='lista_espera').count()

        # Posição na fila
        pos_ida = pos_volta = 0
        if inscricao:
            if inscricao.status_ida == 'lista_espera':
                pos_ida = QueueService.get_wait_position(inscricao, 'ida')
            if inscricao.status_volta == 'lista_espera':
                pos_volta = QueueService.get_wait_position(inscricao, 'volta')

        # Countdown
        seconds_until = TimeWindowEngine.seconds_until_next() if not janela_aberta else None

        context = {
            'perfil': perfil,
            'config': config,
            'inscricao': inscricao,
            'janela_aberta': janela_aberta,
            'confirmados_ida': confirmados_ida,
            'confirmados_volta': confirmados_volta,
            'espera_ida': espera_ida,
            'espera_volta': espera_volta,
            'pos_ida': pos_ida,
            'pos_volta': pos_volta,
            'capacidade': config.capacidade if config else 0,
            'seconds_until': seconds_until,
            'pontos_ida': PontoEmbarque.ativos_ida(),
            'pontos_volta': PontoEmbarque.ativos_volta(),
            'show_navbar': True,
            'active_tab': 'ticket',
        }
        return render(request, 'core/dashboard.html', context)


class InscricaoView(LoginRequiredMixin, View):
    """Cria ou modifica inscrição."""

    @transaction.atomic
    def post(self, request):
        perfil = request.user.perfil

        if not TimeWindowEngine.is_open():
            return HttpResponseForbidden('Inscrições fechadas.')

        ponto_ida_id = request.POST.get('ponto_ida') or None
        ponto_volta_id = request.POST.get('ponto_volta') or None

        if not ponto_ida_id and not ponto_volta_id:
            return redirect('dashboard')

        now = timezone.now()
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
            # IDA
            if ponto_ida_id:
                if not inscricao.ponto_ida_id:
                    inscricao.ordem_chegada_ida = now
                inscricao.ponto_ida_id = ponto_ida_id
            else:
                if inscricao.ponto_ida_id and inscricao.status_ida == 'confirmado':
                    inscricao.ponto_ida_id = None
                    inscricao.status_ida = ''
                    inscricao.ordem_chegada_ida = None
                    inscricao.save()
                    QueueService.promote_next('ida')
                    inscricao.refresh_from_db()
                else:
                    inscricao.ponto_ida_id = None
                    inscricao.status_ida = ''
                    inscricao.ordem_chegada_ida = None

            # VOLTA
            if ponto_volta_id:
                if not inscricao.ponto_volta_id:
                    inscricao.ordem_chegada_volta = now
                inscricao.ponto_volta_id = ponto_volta_id
            else:
                if inscricao.ponto_volta_id and inscricao.status_volta == 'confirmado':
                    inscricao.ponto_volta_id = None
                    inscricao.status_volta = ''
                    inscricao.ordem_chegada_volta = None
                    inscricao.save()
                    QueueService.promote_next('volta')
                    inscricao.refresh_from_db()
                else:
                    inscricao.ponto_volta_id = None
                    inscricao.status_volta = ''
                    inscricao.ordem_chegada_volta = None

            inscricao.save()

            # Deleta se ambos nulos
            if not inscricao.ponto_ida_id and not inscricao.ponto_volta_id:
                inscricao.delete()
                return redirect('dashboard')

        # Atribui status
        if inscricao.ponto_ida_id and not inscricao.status_ida:
            QueueService.assign_status(inscricao, 'ida')
        if inscricao.ponto_volta_id and not inscricao.status_volta:
            QueueService.assign_status(inscricao, 'volta')

        return redirect('dashboard')


class CancelTrechoView(LoginRequiredMixin, View):
    """Cancela um trecho específico."""

    @transaction.atomic
    def post(self, request, trecho):
        perfil = request.user.perfil
        inscricao = Inscricao.objects.select_for_update().filter(perfil=perfil).first()
        if not inscricao:
            return redirect('dashboard')

        if trecho == 'ida':
            was_confirmed = inscricao.status_ida == 'confirmado'
            inscricao.ponto_ida = None
            inscricao.status_ida = ''
            inscricao.ordem_chegada_ida = None
        elif trecho == 'volta':
            was_confirmed = inscricao.status_volta == 'confirmado'
            inscricao.ponto_volta = None
            inscricao.status_volta = ''
            inscricao.ordem_chegada_volta = None
        else:
            return redirect('dashboard')

        # Deleta se ambos vazios
        if not inscricao.ponto_ida and not inscricao.ponto_volta:
            inscricao.delete()
        else:
            inscricao.save()

        # Promove próximo
        if was_confirmed:
            QueueService.promote_next(trecho)

        return redirect('dashboard')


class StatusPanelFragment(LoginRequiredMixin, View):
    """Fragmento HTMX — painel de status atualizado a cada 3s."""

    def get(self, request):
        perfil = request.user.perfil
        config = ConfiguracaoOnibus.load()
        inscricao = Inscricao.objects.filter(perfil=perfil).first()

        context = {
            'config': config,
            'inscricao': inscricao,
            'janela_aberta': TimeWindowEngine.is_open(),
            'confirmados_ida': Inscricao.objects.filter(status_ida='confirmado').count(),
            'confirmados_volta': Inscricao.objects.filter(status_volta='confirmado').count(),
            'espera_ida': Inscricao.objects.filter(status_ida='lista_espera').count(),
            'espera_volta': Inscricao.objects.filter(status_volta='lista_espera').count(),
            'capacidade': config.capacidade if config else 0,
            'pos_ida': QueueService.get_wait_position(inscricao, 'ida') if inscricao and inscricao.status_ida == 'lista_espera' else 0,
            'pos_volta': QueueService.get_wait_position(inscricao, 'volta') if inscricao and inscricao.status_volta == 'lista_espera' else 0,
            'seconds_until': TimeWindowEngine.seconds_until_next() if not TimeWindowEngine.is_open() else None,
            'pontos_ida': PontoEmbarque.ativos_ida(),
            'pontos_volta': PontoEmbarque.ativos_volta(),
        }
        return render(request, 'core/partials/status_panel.html', context)


class PassageirosView(LoginRequiredMixin, View):
    """Lista de passageiros confirmados."""

    def get(self, request):
        trecho = request.GET.get('trecho', 'ida')
        busca = request.GET.get('q', '')

        if trecho == 'volta':
            qs = Inscricao.objects.filter(status_volta='confirmado').select_related('perfil', 'ponto_volta')
            if busca:
                qs = qs.filter(perfil__nome_completo__icontains=busca)
            passageiros = qs.order_by('ponto_volta__ordem', 'perfil__nome_completo')
        else:
            qs = Inscricao.objects.filter(status_ida='confirmado').select_related('perfil', 'ponto_ida')
            if busca:
                qs = qs.filter(perfil__nome_completo__icontains=busca)
            passageiros = qs.order_by('ponto_ida__ordem', 'perfil__nome_completo')

        total_ida = Inscricao.objects.filter(status_ida='confirmado').count()
        total_volta = Inscricao.objects.filter(status_volta='confirmado').count()

        # Se request HTMX, retorna apenas o fragmento
        if request.headers.get('HX-Request'):
            return render(request, 'core/partials/passenger_list.html', {
                'passageiros': passageiros,
                'trecho': trecho,
            })

        return render(request, 'core/passageiros.html', {
            'passageiros': passageiros,
            'trecho': trecho,
            'total_ida': total_ida,
            'total_volta': total_volta,
            'busca': busca,
            'show_navbar': True,
            'active_tab': 'lista',
        })
