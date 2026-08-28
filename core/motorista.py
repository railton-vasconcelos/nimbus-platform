"""
Painel do Motorista — acesso via senha fixa (sem login no sistema).

URLs:
    /motorista/                → Login (pede senha)
    /motorista/painel/         → Dashboard com resumo ida/volta
    /motorista/painel/ida/     → Lista de passageiros da ida + chamada
    /motorista/painel/volta/   → Lista de passageiros da volta + chamada
"""

from functools import wraps

from django.shortcuts import render, redirect
from django.http import HttpResponseForbidden, JsonResponse
from django.views import View
from django.utils import timezone
from datetime import timedelta

from .models import ConfiguracaoOnibus, Inscricao, PontoEmbarque
from attendance.models import Chamada


# ---------------------------------------------------------------------------
# Decorador / Mixin para verificar sessão do motorista
# ---------------------------------------------------------------------------

MOTORISTA_SESSION_KEY = 'motorista_autenticado'
MOTORISTA_SESSION_EXPIRY = 'motorista_expira_em'
SESSION_DURATION_HOURS = 12


def motorista_required(view_func):
    """Decorador que verifica se o motorista está autenticado via sessão."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        # Verifica se a sessão existe e não expirou
        if not request.session.get(MOTORISTA_SESSION_KEY):
            return redirect('motorista_login')
        
        expira_em = request.session.get(MOTORISTA_SESSION_EXPIRY)
        if expira_em:
            from datetime import datetime
            try:
                expira_dt = datetime.fromisoformat(expira_em)
                if timezone.now() > timezone.make_aware(expira_dt) if timezone.is_naive(expira_dt) else expira_dt:
                    # Sessão expirada
                    request.session.pop(MOTORISTA_SESSION_KEY, None)
                    request.session.pop(MOTORISTA_SESSION_EXPIRY, None)
                    return redirect('motorista_login')
            except (ValueError, TypeError):
                pass
        
        return view_func(request, *args, **kwargs)
    return wrapper


class MotoristaRequiredMixin:
    """Mixin para CBVs que requer autenticação do motorista."""
    
    def dispatch(self, request, *args, **kwargs):
        if not request.session.get(MOTORISTA_SESSION_KEY):
            return redirect('motorista_login')
        
        expira_em = request.session.get(MOTORISTA_SESSION_EXPIRY)
        if expira_em:
            from datetime import datetime
            try:
                expira_dt = datetime.fromisoformat(expira_em)
                if timezone.is_naive(expira_dt):
                    expira_dt = timezone.make_aware(expira_dt)
                if timezone.now() > expira_dt:
                    request.session.pop(MOTORISTA_SESSION_KEY, None)
                    request.session.pop(MOTORISTA_SESSION_EXPIRY, None)
                    return redirect('motorista_login')
            except (ValueError, TypeError):
                pass
        
        return super().dispatch(request, *args, **kwargs)


# ---------------------------------------------------------------------------
# Views
# ---------------------------------------------------------------------------

class MotoristaLoginView(View):
    """GET: formulário de senha. POST: valida senha e cria sessão."""
    
    def get(self, request):
        # Se já está autenticado, redireciona pro painel
        if request.session.get(MOTORISTA_SESSION_KEY):
            return redirect('motorista_painel')
        
        config = ConfiguracaoOnibus.load()
        if not config or not config.senha_motorista:
            # Painel do motorista desativado
            return render(request, 'motorista/desativado.html')
        
        return render(request, 'motorista/login.html', {
            'erro': request.GET.get('erro'),
        })
    
    def post(self, request):
        config = ConfiguracaoOnibus.load()
        if not config or not config.senha_motorista:
            return redirect('motorista_login')
        
        senha = request.POST.get('senha', '').strip()
        
        if senha == config.senha_motorista:
            # Autenticação bem-sucedida
            request.session[MOTORISTA_SESSION_KEY] = True
            expira = timezone.now() + timedelta(hours=SESSION_DURATION_HOURS)
            request.session[MOTORISTA_SESSION_EXPIRY] = expira.isoformat()
            return redirect('motorista_painel')
        else:
            return redirect('motorista_login')


class MotoristaLogoutView(View):
    """Encerra sessão do motorista."""
    
    def get(self, request):
        request.session.pop(MOTORISTA_SESSION_KEY, None)
        request.session.pop(MOTORISTA_SESSION_EXPIRY, None)
        return redirect('motorista_login')


class MotoristaPainelView(MotoristaRequiredMixin, View):
    """Dashboard do motorista com resumo de ida e volta."""
    
    def get(self, request):
        config = ConfiguracaoOnibus.load()
        
        # Contadores IDA
        confirmados_ida = Inscricao.objects.filter(status_ida='confirmado').count()
        espera_ida = Inscricao.objects.filter(status_ida='lista_espera').count()
        
        # Contadores VOLTA
        confirmados_volta = Inscricao.objects.filter(status_volta='confirmado').count()
        espera_volta = Inscricao.objects.filter(status_volta='lista_espera').count()
        
        # Verificar se já foi consolidada nesta semana
        uma_semana_atras = timezone.now() - timedelta(days=7)
        consolidada_ida = Chamada.objects.filter(
            trecho='ida', consolidada=True, consolidada_em__gte=uma_semana_atras
        ).exists()
        consolidada_volta = Chamada.objects.filter(
            trecho='volta', consolidada=True, consolidada_em__gte=uma_semana_atras
        ).exists()
        
        # Contadores de presença (chamadas não consolidadas)
        presentes_ida = Chamada.objects.filter(trecho='ida', consolidada=False, presente=True).count()
        presentes_volta = Chamada.objects.filter(trecho='volta', consolidada=False, presente=True).count()
        
        return render(request, 'motorista/painel.html', {
            'config': config,
            'confirmados_ida': confirmados_ida,
            'espera_ida': espera_ida,
            'confirmados_volta': confirmados_volta,
            'espera_volta': espera_volta,
            'consolidada_ida': consolidada_ida,
            'consolidada_volta': consolidada_volta,
            'presentes_ida': presentes_ida,
            'presentes_volta': presentes_volta,
            'total_ida': confirmados_ida + espera_ida,
            'total_volta': confirmados_volta + espera_volta,
        })


class MotoristaChamadaView(MotoristaRequiredMixin, View):
    """Lista de passageiros para chamada (ida ou volta)."""
    
    TRECHOS_VALIDOS = ('ida', 'volta')
    
    def get(self, request, trecho):
        if trecho not in self.TRECHOS_VALIDOS:
            return redirect('motorista_painel')
        
        ponto_filter = request.GET.getlist('ponto')
        busca = request.GET.get('q', '')
        
        # Query de passageiros
        if trecho == 'volta':
            qs = Inscricao.objects.filter(
                status_volta__in=['confirmado', 'lista_espera']
            ).select_related('perfil', 'ponto_volta')
            if ponto_filter:
                qs = qs.filter(ponto_volta_id__in=ponto_filter)
            if busca:
                qs = qs.filter(perfil__nome_civil__icontains=busca)
            passageiros = qs.order_by('ordem_chegada_volta', 'id')
            pontos = PontoEmbarque.ativos_volta()
        else:
            qs = Inscricao.objects.filter(
                status_ida__in=['confirmado', 'lista_espera']
            ).select_related('perfil', 'ponto_ida')
            if ponto_filter:
                qs = qs.filter(ponto_ida_id__in=ponto_filter)
            if busca:
                qs = qs.filter(perfil__nome_civil__icontains=busca)
            passageiros = qs.order_by('ordem_chegada_ida', 'id')
            pontos = PontoEmbarque.ativos_ida()
        
        # Chamadas existentes (não consolidadas)
        chamadas_existentes = {
            c.perfil_id: c 
            for c in Chamada.objects.filter(trecho=trecho, consolidada=False)
        }
        
        # Verificar se já consolidou nesta semana
        uma_semana_atras = timezone.now() - timedelta(days=7)
        consolidada = Chamada.objects.filter(
            trecho=trecho, consolidada=True, consolidada_em__gte=uma_semana_atras
        ).exists()
        
        # Contadores
        total = passageiros.count()
        presentes = sum(
            1 for p in passageiros
            if chamadas_existentes.get(p.perfil_id) and chamadas_existentes[p.perfil_id].presente
        )
        ausentes = total - presentes
        
        # Separar confirmados e lista de espera para exibição
        field_status = f'status_{trecho}'
        confirmados = [p for p in passageiros if getattr(p, field_status) == 'confirmado']
        lista_espera = [p for p in passageiros if getattr(p, field_status) == 'lista_espera']
        
        # Se HTMX request, retorna fragmento
        if request.headers.get('HX-Request'):
            return render(request, 'motorista/partials/chamada_list.html', {
                'passageiros': passageiros,
                'confirmados': confirmados,
                'lista_espera': lista_espera,
                'chamadas': chamadas_existentes,
                'trecho': trecho,
                'consolidada': consolidada,
            })
        
        return render(request, 'motorista/chamada.html', {
            'passageiros': passageiros,
            'confirmados': confirmados,
            'lista_espera': lista_espera,
            'chamadas': chamadas_existentes,
            'trecho': trecho,
            'consolidada': consolidada,
            'total': total,
            'presentes': presentes,
            'ausentes': ausentes,
            'pontos': pontos,
            'ponto_filter': ponto_filter,
            'busca': busca,
        })


class MotoristaMarcarPresencaView(MotoristaRequiredMixin, View):
    """Toggle presença via HTMX (motorista pode fazer chamada)."""
    
    TRECHOS_VALIDOS = ('ida', 'volta')
    
    def post(self, request, perfil_id, trecho):
        if trecho not in self.TRECHOS_VALIDOS:
            return HttpResponseForbidden()
        
        # Validar que o perfil está inscrito neste trecho
        field_filter = {f'status_{trecho}__in': ['confirmado', 'lista_espera'], 'perfil_id': perfil_id}
        if not Inscricao.objects.filter(**field_filter).exists():
            return HttpResponseForbidden()
        
        # Verificar se já foi consolidada
        uma_semana_atras = timezone.now() - timedelta(days=7)
        if Chamada.objects.filter(trecho=trecho, consolidada=True, consolidada_em__gte=uma_semana_atras).exists():
            return HttpResponseForbidden()
        
        chamada, created = Chamada.objects.get_or_create(
            perfil_id=perfil_id, trecho=trecho, consolidada=False,
            defaults={'presente': True, 'registrado_por': None}
        )
        if not created:
            chamada.presente = not chamada.presente
            chamada.save()
        
        # Retorna checkbox atualizado
        response = render(request, 'motorista/partials/checkbox.html', {
            'chamada': chamada, 'perfil_id': perfil_id, 'trecho': trecho,
        })
        response['HX-Trigger'] = 'presenca-changed'
        return response


class MotoristaContadoresFragment(MotoristaRequiredMixin, View):
    """Fragment HTMX: retorna contadores atualizados."""
    
    TRECHOS_VALIDOS = ('ida', 'volta')
    
    def get(self, request, trecho):
        if trecho not in self.TRECHOS_VALIDOS:
            return JsonResponse({'error': 'trecho inválido'}, status=400)
        
        # Query de passageiros
        if trecho == 'volta':
            total = Inscricao.objects.filter(status_volta__in=['confirmado', 'lista_espera']).count()
        else:
            total = Inscricao.objects.filter(status_ida__in=['confirmado', 'lista_espera']).count()
        
        presentes = Chamada.objects.filter(trecho=trecho, consolidada=False, presente=True).count()
        ausentes = total - presentes
        
        return render(request, 'motorista/partials/contadores.html', {
            'total': total,
            'presentes': presentes,
            'ausentes': ausentes,
            'trecho': trecho,
        })


class MotoristaDownloadListaView(MotoristaRequiredMixin, View):
    """GET: exibe lista de passageiros para impressão (mesmo formato do admin)."""
    
    TRECHOS_VALIDOS = ('ida', 'volta', 'ambos')
    
    def get(self, request, trecho):
        if trecho not in self.TRECHOS_VALIDOS:
            return redirect('motorista_painel')
        
        config = ConfiguracaoOnibus.load()
        logo_url = ''
        if config and config.logo_municipio:
            logo_url = request.build_absolute_uri(config.logo_municipio.url)
        
        # Para "ambos", usa template multi
        if trecho == 'ambos':
            inscricoes_ida = Inscricao.objects.filter(
                status_ida__in=['confirmado', 'lista_espera']
            ).select_related('perfil', 'ponto_ida').order_by('ordem_chegada_ida', 'id')
            inscricoes_volta = Inscricao.objects.filter(
                status_volta__in=['confirmado', 'lista_espera']
            ).select_related('perfil', 'ponto_volta').order_by('ordem_chegada_volta', 'id')
            
            return render(request, 'admin_panel/lista_print_multi.html', {
                'trecho': trecho,
                'inscricoes_ida': inscricoes_ida,
                'inscricoes_volta': inscricoes_volta,
                'total_ida': inscricoes_ida.count(),
                'total_volta': inscricoes_volta.count(),
                'data': timezone.localtime().strftime("%d/%m/%Y %H:%M"),
                'logo_url': logo_url,
            })
        
        # Para ida ou volta individual
        if trecho == 'volta':
            inscricoes = Inscricao.objects.filter(
                status_volta__in=['confirmado', 'lista_espera']
            ).select_related('perfil', 'ponto_volta').order_by('ordem_chegada_volta', 'id')
        else:
            inscricoes = Inscricao.objects.filter(
                status_ida__in=['confirmado', 'lista_espera']
            ).select_related('perfil', 'ponto_ida').order_by('ordem_chegada_ida', 'id')
        
        total_confirmados = inscricoes.filter(**{f'status_{trecho}': 'confirmado'}).count()
        total_espera = inscricoes.filter(**{f'status_{trecho}': 'lista_espera'}).count()
        
        return render(request, 'admin_panel/lista_print.html', {
            'inscricoes': inscricoes,
            'trecho': trecho,
            'total': inscricoes.count(),
            'total_confirmados': total_confirmados,
            'total_espera': total_espera,
            'data': timezone.localtime().strftime("%d/%m/%Y %H:%M"),
            'logo_url': logo_url,
        })
