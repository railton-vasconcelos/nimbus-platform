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


def _get_inicio_semana_iso():
    """Retorna o início da semana ISO atual (segunda-feira 00:00)."""
    hoje = timezone.localdate()
    dias_desde_segunda = hoje.weekday()
    inicio_semana = hoje - timedelta(days=dias_desde_segunda)
    return timezone.make_aware(
        timezone.datetime(inicio_semana.year, inicio_semana.month, inicio_semana.day, 0, 0, 0)
    )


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
        
        # Verificar se já foi consolidada nesta semana ISO
        inicio_semana = _get_inicio_semana_iso()
        consolidada_ida = Chamada.objects.filter(
            trecho='ida', consolidada=True, consolidada_em__gte=inicio_semana
        ).exists()
        consolidada_volta = Chamada.objects.filter(
            trecho='volta', consolidada=True, consolidada_em__gte=inicio_semana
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
        
        # Verificar se já consolidou nesta semana ISO
        inicio_semana = _get_inicio_semana_iso()
        consolidada = Chamada.objects.filter(
            trecho=trecho, consolidada=True, consolidada_em__gte=inicio_semana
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
        espera_count = len(lista_espera)
        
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
            'espera': espera_count,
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
        
        # Verificar se já foi consolidada nesta semana ISO
        inicio_semana = _get_inicio_semana_iso()
        if Chamada.objects.filter(trecho=trecho, consolidada=True, consolidada_em__gte=inicio_semana).exists():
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
            espera = Inscricao.objects.filter(status_volta='lista_espera').count()
        else:
            total = Inscricao.objects.filter(status_ida__in=['confirmado', 'lista_espera']).count()
            espera = Inscricao.objects.filter(status_ida='lista_espera').count()
        
        presentes = Chamada.objects.filter(trecho=trecho, consolidada=False, presente=True).count()
        ausentes = total - presentes
        
        return render(request, 'motorista/partials/contadores.html', {
            'total': total,
            'presentes': presentes,
            'ausentes': ausentes,
            'espera': espera,
            'trecho': trecho,
        })


class MotoristaDownloadListaView(MotoristaRequiredMixin, View):
    """GET: gera PDF da lista de passageiros para download direto."""
    
    TRECHOS_VALIDOS = ('ida', 'volta', 'ambos')
    
    def get(self, request, trecho):
        from django.http import HttpResponse
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER, TA_LEFT
        import io
        
        if trecho not in self.TRECHOS_VALIDOS:
            return redirect('motorista_painel')
        
        # Buscar dados
        inscricoes_ida = None
        inscricoes_volta = None
        
        if trecho in ('ida', 'ambos'):
            inscricoes_ida = list(Inscricao.objects.filter(
                status_ida__in=['confirmado', 'lista_espera']
            ).select_related('perfil', 'ponto_ida').order_by('status_ida', 'ordem_chegada_ida', 'id'))
        
        if trecho in ('volta', 'ambos'):
            inscricoes_volta = list(Inscricao.objects.filter(
                status_volta__in=['confirmado', 'lista_espera']
            ).select_related('perfil', 'ponto_volta').order_by('status_volta', 'ordem_chegada_volta', 'id'))
        
        # Criar PDF em memória
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4,
                                leftMargin=1.5*cm, rightMargin=1.5*cm,
                                topMargin=1.5*cm, bottomMargin=1.5*cm)
        
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle('Title2', parent=styles['Title'], fontSize=18, spaceAfter=6)
        subtitle_style = ParagraphStyle('Subtitle', parent=styles['Normal'], fontSize=10, textColor=colors.grey, spaceAfter=16)
        heading_style = ParagraphStyle('Heading', parent=styles['Heading2'], fontSize=12, spaceBefore=16, spaceAfter=8, textColor=colors.HexColor('#10B981'))
        heading_volta_style = ParagraphStyle('HeadingVolta', parent=heading_style, textColor=colors.HexColor('#3B82F6'))
        heading_espera_style = ParagraphStyle('HeadingEspera', parent=heading_style, textColor=colors.HexColor('#F59E0B'))
        
        elements = []
        data_geracao = timezone.localtime().strftime("%d/%m/%Y %H:%M")
        
        def add_lista_section(inscricoes, trecho_nome, is_ida=True):
            confirmados = [i for i in inscricoes if getattr(i, f'status_{trecho_nome}') == 'confirmado']
            espera = [i for i in inscricoes if getattr(i, f'status_{trecho_nome}') == 'lista_espera']
            
            # Título da seção
            elements.append(Paragraph(f'Lista de {trecho_nome.upper()}', heading_style if is_ida else heading_volta_style))
            elements.append(Paragraph(f'{len(confirmados)} confirmados · {len(espera)} em espera', subtitle_style))
            
            # Tabela de confirmados
            if confirmados:
                data = [['#', 'Nome', 'Ponto']]
                for idx, insc in enumerate(confirmados, 1):
                    ponto = insc.ponto_ida if trecho_nome == 'ida' else insc.ponto_volta
                    data.append([str(idx), insc.perfil.nome_completo, ponto.nome if ponto else '-'])
                
                table = Table(data, colWidths=[1*cm, 11*cm, 5*cm])
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#10B981') if is_ida else colors.HexColor('#3B82F6')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, -1), 9),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
                    ('ALIGN', (0, 0), (0, -1), 'CENTER'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F9FAFB')]),
                    ('LEFTPADDING', (0, 0), (-1, -1), 6),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                    ('TOPPADDING', (0, 0), (-1, -1), 4),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                ]))
                elements.append(table)
            
            # Tabela de lista de espera
            if espera:
                elements.append(Spacer(1, 0.4*cm))
                elements.append(Paragraph(f'Lista de Espera ({len(espera)})', heading_espera_style))
                
                data = [['Pos.', 'Nome', 'Ponto']]
                for idx, insc in enumerate(espera, 1):
                    ponto = insc.ponto_ida if trecho_nome == 'ida' else insc.ponto_volta
                    data.append([f'{idx}º', insc.perfil.nome_completo, ponto.nome if ponto else '-'])
                
                table = Table(data, colWidths=[1*cm, 11*cm, 5*cm])
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F59E0B')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, -1), 9),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
                    ('ALIGN', (0, 0), (0, -1), 'CENTER'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#FFFBEB')]),
                    ('LEFTPADDING', (0, 0), (-1, -1), 6),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                    ('TOPPADDING', (0, 0), (-1, -1), 4),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                ]))
                elements.append(table)
        
        # Título do documento
        if trecho == 'ambos':
            elements.append(Paragraph('Lista de Passageiros', title_style))
        else:
            elements.append(Paragraph(f'Lista de Passageiros — {trecho.upper()}', title_style))
        elements.append(Paragraph(f'Gerado em {data_geracao}', subtitle_style))
        
        # Adicionar seções
        if inscricoes_ida:
            add_lista_section(inscricoes_ida, 'ida', is_ida=True)
        
        if inscricoes_ida and inscricoes_volta:
            elements.append(Spacer(1, 1*cm))
        
        if inscricoes_volta:
            add_lista_section(inscricoes_volta, 'volta', is_ida=False)
        
        # Rodapé
        elements.append(Spacer(1, 1*cm))
        elements.append(Paragraph(
            'Nimbus — Transporte Universitário',
            ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, textColor=colors.grey, alignment=TA_CENTER)
        ))
        
        doc.build(elements)
        
        # Retornar PDF
        buffer.seek(0)
        filename = f'lista_{trecho}_{timezone.localdate().strftime("%Y%m%d")}.pdf'
        
        response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
