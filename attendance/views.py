from django.shortcuts import render, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponseForbidden
from django.views import View
from django.utils import timezone
from django.db import transaction

from core.models import Inscricao, PontoEmbarque
from .models import Chamada, Falta
from .services import PunishmentEngine


def _get_chamada_queryset(trecho, ponto_filter='', busca=''):
    """Helper: retorna queryset de passageiros confirmados filtrado por trecho, ponto e busca."""
    if trecho == 'volta':
        qs = Inscricao.objects.filter(status_volta='confirmado').select_related('perfil', 'ponto_volta')
        if ponto_filter:
            qs = qs.filter(ponto_volta_id=ponto_filter)
        if busca:
            qs = qs.filter(perfil__nome_completo__icontains=busca)
        return qs.order_by('ponto_volta__ordem', 'perfil__nome_completo')
    else:
        qs = Inscricao.objects.filter(status_ida='confirmado').select_related('perfil', 'ponto_ida')
        if ponto_filter:
            qs = qs.filter(ponto_ida_id=ponto_filter)
        if busca:
            qs = qs.filter(perfil__nome_completo__icontains=busca)
        return qs.order_by('ponto_ida__ordem', 'perfil__nome_completo')


def _get_chamada_counters(passageiros, chamadas_existentes):
    """Helper: calcula contadores total/presentes/ausentes."""
    total = passageiros.count()
    presentes = sum(
        1 for p in passageiros
        if chamadas_existentes.get(p.perfil_id) and chamadas_existentes[p.perfil_id].presente
    )
    ausentes = total - presentes
    return total, presentes, ausentes


class ChamadaView(LoginRequiredMixin, View):
    """Tela de chamada — lista passageiros confirmados com checkboxes."""

    def get(self, request):
        perfil = request.user.perfil
        if perfil.role not in ('admin', 'chamada', 'chamada_est'):
            return HttpResponseForbidden()

        trecho = request.GET.get('trecho', 'ida')
        ponto_filter = request.GET.get('ponto', '')
        busca = request.GET.get('q', '')

        passageiros = _get_chamada_queryset(trecho, ponto_filter, busca)

        # Status de presença existente
        chamadas_existentes = {c.perfil_id: c for c in Chamada.objects.filter(trecho=trecho)}

        # Verificar se já foi consolidada
        consolidada = Chamada.objects.filter(trecho=trecho, consolidada=True).exists()

        # Contadores
        total, presentes, ausentes = _get_chamada_counters(passageiros, chamadas_existentes)

        pontos = PontoEmbarque.ativos_ida() if trecho == 'ida' else PontoEmbarque.ativos_volta()

        # Se HTMX request, retorna fragmento
        if request.headers.get('HX-Request'):
            return render(request, 'attendance/partials/chamada_list.html', {
                'passageiros': passageiros, 'chamadas': chamadas_existentes,
                'trecho': trecho, 'consolidada': consolidada,
            })

        return render(request, 'attendance/chamada.html', {
            'passageiros': passageiros, 'chamadas': chamadas_existentes,
            'trecho': trecho, 'consolidada': consolidada,
            'total': total, 'presentes': presentes, 'ausentes': ausentes,
            'pontos': pontos, 'ponto_filter': ponto_filter, 'busca': busca,
            'show_navbar': False,
        })


class MarcarPresencaView(LoginRequiredMixin, View):
    """Toggle presença via HTMX."""

    def post(self, request, perfil_id, trecho):
        user_perfil = request.user.perfil
        if user_perfil.role not in ('admin', 'chamada', 'chamada_est'):
            return HttpResponseForbidden()

        chamada, created = Chamada.objects.get_or_create(
            perfil_id=perfil_id, trecho=trecho,
            defaults={'presente': True, 'registrado_por': user_perfil}
        )
        if not created:
            chamada.presente = not chamada.presente
            chamada.registrado_por = user_perfil
            chamada.save()

        # Retorna checkbox atualizado
        return render(request, 'attendance/partials/checkbox.html', {
            'chamada': chamada, 'perfil_id': perfil_id, 'trecho': trecho,
        })


class ConsolidarChamadaView(LoginRequiredMixin, View):
    """Consolida chamada — marca faltas em ausentes."""

    @transaction.atomic
    def post(self, request, trecho):
        user_perfil = request.user.perfil
        if user_perfil.role != 'admin':
            return HttpResponseForbidden()

        # Verifica se já consolidou
        if Chamada.objects.filter(trecho=trecho, consolidada=True).exists():
            return redirect('/chamada/')

        # Pega confirmados no trecho
        if trecho == 'ida':
            confirmados = Inscricao.objects.filter(status_ida='confirmado')
        else:
            confirmados = Inscricao.objects.filter(status_volta='confirmado')

        # Marca falta em quem não foi marcado presente
        chamadas_presentes = set(
            Chamada.objects.filter(trecho=trecho, presente=True).values_list('perfil_id', flat=True)
        )

        now = timezone.now()
        for insc in confirmados:
            if insc.perfil_id not in chamadas_presentes:
                PunishmentEngine.registrar_falta(insc.perfil, trecho)

        # Marca todas as chamadas como consolidadas
        Chamada.objects.filter(trecho=trecho).update(
            consolidada=True, consolidada_em=now, consolidada_por=user_perfil
        )

        return redirect(f'/chamada/?trecho={trecho}')


class ChamadaListFragment(LoginRequiredMixin, View):
    """Fragmento HTMX: retorna lista de passageiros filtrada por trecho, ponto e busca."""

    def get(self, request, trecho):
        perfil = request.user.perfil
        if perfil.role not in ('admin', 'chamada', 'chamada_est'):
            return HttpResponseForbidden()

        ponto_filter = request.GET.get('ponto', '')
        busca = request.GET.get('q', '')

        passageiros = _get_chamada_queryset(trecho, ponto_filter, busca)
        chamadas_existentes = {c.perfil_id: c for c in Chamada.objects.filter(trecho=trecho)}
        consolidada = Chamada.objects.filter(trecho=trecho, consolidada=True).exists()

        return render(request, 'attendance/partials/chamada_list.html', {
            'passageiros': passageiros,
            'chamadas': chamadas_existentes,
            'trecho': trecho,
            'consolidada': consolidada,
        })


class ChamadaCountersFragment(LoginRequiredMixin, View):
    """Fragmento HTMX: retorna contadores (total, presentes, ausentes) para um trecho."""

    def get(self, request, trecho):
        perfil = request.user.perfil
        if perfil.role not in ('admin', 'chamada', 'chamada_est'):
            return HttpResponseForbidden()

        ponto_filter = request.GET.get('ponto', '')
        busca = request.GET.get('q', '')

        passageiros = _get_chamada_queryset(trecho, ponto_filter, busca)
        chamadas_existentes = {c.perfil_id: c for c in Chamada.objects.filter(trecho=trecho)}
        total, presentes, ausentes = _get_chamada_counters(passageiros, chamadas_existentes)

        return render(request, 'attendance/partials/counters.html', {
            'total': total,
            'presentes': presentes,
            'ausentes': ausentes,
            'trecho': trecho,
        })
