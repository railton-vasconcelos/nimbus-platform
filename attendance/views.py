from django.shortcuts import render, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponseForbidden
from django.views import View
from django.utils import timezone
from django.db import transaction
from django.db.models import Count, Q
from datetime import timedelta

from core.models import Inscricao, PontoEmbarque
from .models import Chamada, Falta
from .services import PunishmentEngine


def _get_inicio_semana_iso():
    """Retorna o início da semana ISO atual (segunda-feira 00:00)."""
    hoje = timezone.localdate()
    # weekday() retorna 0=segunda, 6=domingo
    dias_desde_segunda = hoje.weekday()
    inicio_semana = hoje - timedelta(days=dias_desde_segunda)
    return timezone.make_aware(
        timezone.datetime(inicio_semana.year, inicio_semana.month, inicio_semana.day, 0, 0, 0)
    )


def _get_chamada_queryset(trecho, ponto_filter=None, busca=''):
    """Helper: retorna queryset de passageiros (confirmados + lista de espera) filtrado por trecho, pontos e busca."""
    if ponto_filter is None:
        ponto_filter = []
    if trecho == 'volta':
        qs = Inscricao.objects.filter(status_volta__in=['confirmado', 'lista_espera']).select_related('perfil', 'ponto_volta')
        if ponto_filter:
            qs = qs.filter(ponto_volta_id__in=ponto_filter)
        if busca:
            qs = qs.filter(perfil__nome_civil__icontains=busca)
        return qs.order_by('ordem_chegada_volta', 'id')
    else:
        qs = Inscricao.objects.filter(status_ida__in=['confirmado', 'lista_espera']).select_related('perfil', 'ponto_ida')
        if ponto_filter:
            qs = qs.filter(ponto_ida_id__in=ponto_filter)
        if busca:
            qs = qs.filter(perfil__nome_civil__icontains=busca)
        return qs.order_by('ordem_chegada_ida', 'id')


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
        ponto_filter = request.GET.getlist('ponto')
        busca = request.GET.get('q', '')

        passageiros = _get_chamada_queryset(trecho, ponto_filter, busca)

        # Status de presença existente (only non-consolidated records for current session)
        chamadas_existentes = {c.perfil_id: c for c in Chamada.objects.filter(trecho=trecho, consolidada=False)}

        # Verificar se já foi consolidada NESTA SEMANA ISO (segunda a domingo)
        inicio_semana = _get_inicio_semana_iso()
        consolidada = (
            Chamada.objects.filter(
                trecho=trecho, consolidada=True, consolidada_em__gte=inicio_semana
            ).exists()
            and Inscricao.objects.filter(
                **{f'status_{trecho}__in': ['confirmado', 'lista_espera']}
            ).exists()
        )

        # Contadores
        total, presentes, ausentes = _get_chamada_counters(passageiros, chamadas_existentes)

        # Totais de cada trecho para as abas IDA / VOLTA (idêntico à Lista de Passageiros)
        totals = Inscricao.objects.aggregate(
            total_ida=Count('id', filter=Q(status_ida__in=['confirmado', 'lista_espera'])),
            total_volta=Count('id', filter=Q(status_volta__in=['confirmado', 'lista_espera'])),
        )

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
            'total_ida': totals['total_ida'], 'total_volta': totals['total_volta'],
            'pontos': pontos, 'ponto_filter': ponto_filter, 'busca': busca,
            'show_navbar': True,
            'active_tab': 'chamada',
        })


class MarcarPresencaView(LoginRequiredMixin, View):
    """Toggle presença via HTMX."""

    TRECHOS_VALIDOS = ('ida', 'volta')

    def post(self, request, perfil_id, trecho):
        user_perfil = request.user.perfil
        if user_perfil.role not in ('admin', 'chamada', 'chamada_est'):
            return HttpResponseForbidden()

        if trecho not in self.TRECHOS_VALIDOS:
            return HttpResponseForbidden()

        # Validar que o perfil está inscrito neste trecho (confirmado ou lista de espera)
        field_filter = {f'status_{trecho}__in': ['confirmado', 'lista_espera'], 'perfil_id': perfil_id}
        if not Inscricao.objects.filter(**field_filter).exists():
            return HttpResponseForbidden()

        chamada, created = Chamada.objects.get_or_create(
            perfil_id=perfil_id, trecho=trecho, consolidada=False,
            defaults={'presente': True, 'registrado_por': user_perfil}
        )
        if not created:
            chamada.presente = not chamada.presente
            chamada.registrado_por = user_perfil
            chamada.save()

        # Retorna exclusivamente o botão de alternância do passageiro
        response = render(request, 'attendance/partials/checkbox.html', {
            'chamada': chamada,
            'perfil_id': perfil_id,
            'trecho': trecho,
        })
        # Dispara sincronização autoritativa para o container global de contadores no topo
        response['HX-Trigger'] = 'presenca-changed'
        return response


class ConsolidarChamadaView(LoginRequiredMixin, View):
    """Consolida chamada — marca faltas em ausentes."""

    TRECHOS_VALIDOS = ('ida', 'volta')

    @transaction.atomic
    def post(self, request, trecho):
        user_perfil = request.user.perfil
        if user_perfil.role != 'admin':
            return HttpResponseForbidden()

        if trecho not in self.TRECHOS_VALIDOS:
            return HttpResponseForbidden()

        # Verifica se já consolidou NESTA SEMANA ISO
        inicio_semana = _get_inicio_semana_iso()
        if Chamada.objects.filter(trecho=trecho, consolidada=True, consolidada_em__gte=inicio_semana).exists():
            return redirect('/chamada/')

        # Pega todos inscritos no trecho (confirmados + lista de espera)
        if trecho == 'ida':
            confirmados = Inscricao.objects.filter(status_ida__in=['confirmado', 'lista_espera'])
        else:
            confirmados = Inscricao.objects.filter(status_volta__in=['confirmado', 'lista_espera'])

        # Marca falta em quem não foi marcado presente (apenas chamadas NÃO consolidadas)
        chamadas_presentes = set(
            Chamada.objects.filter(trecho=trecho, consolidada=False, presente=True).values_list('perfil_id', flat=True)
        )

        now = timezone.now()
        for insc in confirmados:
            if insc.perfil_id not in chamadas_presentes:
                PunishmentEngine.registrar_falta(insc.perfil, trecho)

        # Gamificação: atualizar streaks e conquistas
        from accounts.gamification import update_streak, check_achievements_after_chamada
        for insc in confirmados:
            presente = insc.perfil_id in chamadas_presentes
            update_streak(insc.perfil, presente)
            check_achievements_after_chamada(insc.perfil)

        # Marca APENAS as chamadas não consolidadas como consolidadas (não mexe nas antigas)
        Chamada.objects.filter(trecho=trecho, consolidada=False).update(
            consolidada=True, consolidada_em=now, consolidada_por=user_perfil
        )

        # Registrar ViagemSemanal
        from admin_panel.models import ViagemSemanal
        total_confirmados = confirmados.count()
        total_presentes = len(chamadas_presentes)
        total_cancelados_trecho = Inscricao.objects.filter(**{f'status_{trecho}': 'cancelado'}).count()
        ViagemSemanal.objects.update_or_create(
            data=timezone.localdate(),
            trecho=trecho,
            defaults={
                'total_confirmados': total_confirmados,
                'total_presentes': total_presentes,
                'total_ausentes': total_confirmados - total_presentes,
                'total_cancelados': total_cancelados_trecho,
                'consolidado_por': user_perfil,
            }
        )

        # Activity log
        from admin_panel.activity import log_activity
        log_activity('consolidacao', f'Chamada {trecho.upper()} consolidada por {user_perfil.nome_completo}. {total_presentes}/{total_confirmados} presentes.', perfil=user_perfil)

        return redirect(f'/chamada/?trecho={trecho}')


class ChamadaListFragment(LoginRequiredMixin, View):
    """Fragmento HTMX: retorna lista de passageiros filtrada por trecho, ponto e busca."""

    TRECHOS_VALIDOS = ('ida', 'volta')

    def get(self, request, trecho):
        perfil = request.user.perfil
        if perfil.role not in ('admin', 'chamada', 'chamada_est'):
            return HttpResponseForbidden()

        if trecho not in self.TRECHOS_VALIDOS:
            return HttpResponseForbidden()

        ponto_filter = request.GET.getlist('ponto')
        busca = request.GET.get('q', '')

        passageiros = _get_chamada_queryset(trecho, ponto_filter, busca)
        chamadas_existentes = {c.perfil_id: c for c in Chamada.objects.filter(trecho=trecho, consolidada=False)}
        inicio_semana = _get_inicio_semana_iso()
        consolidada = (
            Chamada.objects.filter(
                trecho=trecho, consolidada=True, consolidada_em__gte=inicio_semana
            ).exists()
            and Inscricao.objects.filter(
                **{f'status_{trecho}__in': ['confirmado', 'lista_espera']}
            ).exists()
        )

        return render(request, 'attendance/partials/chamada_list.html', {
            'passageiros': passageiros,
            'chamadas': chamadas_existentes,
            'trecho': trecho,
            'consolidada': consolidada,
        })


class ChamadaCountersFragment(LoginRequiredMixin, View):
    """Fragmento HTMX: retorna contadores (total, presentes, ausentes) para um trecho."""

    TRECHOS_VALIDOS = ('ida', 'volta')

    def get(self, request, trecho):
        perfil = request.user.perfil
        if perfil.role not in ('admin', 'chamada', 'chamada_est'):
            return HttpResponseForbidden()

        if trecho not in self.TRECHOS_VALIDOS:
            return HttpResponseForbidden()

        ponto_filter = request.GET.getlist('ponto')
        busca = request.GET.get('q', '')

        passageiros = _get_chamada_queryset(trecho, ponto_filter, busca)
        chamadas_existentes = {c.perfil_id: c for c in Chamada.objects.filter(trecho=trecho, consolidada=False)}
        total, presentes, ausentes = _get_chamada_counters(passageiros, chamadas_existentes)

        return render(request, 'attendance/partials/counters.html', {
            'total': total,
            'presentes': presentes,
            'ausentes': ausentes,
            'trecho': trecho,
        })


class DesconsolidarChamadaView(LoginRequiredMixin, View):
    """POST: reverte consolidação de um trecho (remove faltas geradas e desmarca consolidada)."""

    TRECHOS_VALIDOS = ('ida', 'volta')

    @transaction.atomic
    def post(self, request, trecho):
        user_perfil = request.user.perfil
        if user_perfil.role != 'admin':
            return HttpResponseForbidden()

        if trecho not in self.TRECHOS_VALIDOS:
            return HttpResponseForbidden()

        # Remover faltas que foram geradas nesta consolidação (hoje, neste trecho)
        from django.utils import timezone
        today = timezone.localdate()
        Falta.objects.filter(
            trecho=trecho,
            data_falta=today,
            removida=False,
            consumida_por_punicao=False,
        ).update(removida=True, motivo_remocao='Desconsolidação pelo admin')

        # Desmarcar consolidação APENAS das chamadas consolidadas NESTA SEMANA ISO (não mexe nas antigas)
        inicio_semana = _get_inicio_semana_iso()
        Chamada.objects.filter(
            trecho=trecho,
            consolidada=True,
            consolidada_em__gte=inicio_semana
        ).update(
            consolidada=False, consolidada_em=None, consolidada_por=None
        )

        return redirect(f'/chamada/?trecho={trecho}')
