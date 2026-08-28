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
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
        import io
        import os
        from django.conf import settings
        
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
        
        # Obter configuração e logo
        config = ConfiguracaoOnibus.load()
        logo_path = None
        if config and config.logo_municipio:
            logo_path = os.path.join(settings.MEDIA_ROOT, str(config.logo_municipio))
            if not os.path.exists(logo_path):
                logo_path = None
        
        # Criar PDF em memória
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4,
                                leftMargin=1.5*cm, rightMargin=1.5*cm,
                                topMargin=1.5*cm, bottomMargin=1.5*cm)
        
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle('Title2', parent=styles['Title'], fontSize=20, spaceAfter=4, fontName='Helvetica-Bold')
        subtitle_style = ParagraphStyle('Subtitle', parent=styles['Normal'], fontSize=10, textColor=colors.HexColor('#71717A'), spaceAfter=16)
        heading_style = ParagraphStyle('Heading', parent=styles['Heading2'], fontSize=12, spaceBefore=20, spaceAfter=10, textColor=colors.HexColor('#18181B'))
        
        elements = []
        data_geracao = timezone.localtime().strftime("%d/%m/%Y %H:%M")
        
        # Header com logo
        if logo_path:
            try:
                logo = Image(logo_path, width=3*cm, height=3*cm)
                logo.hAlign = 'RIGHT'
                
                # Título à esquerda, logo à direita
                if trecho == 'ambos':
                    titulo_texto = 'NIMBUS — Lista de Passageiros'
                else:
                    titulo_texto = f'NIMBUS — Lista de {trecho.upper()}'
                
                header_data = [[
                    Paragraph(f'<b>{titulo_texto}</b><br/><font size="9" color="#71717A">Gerado em {data_geracao}</font>', 
                              ParagraphStyle('HeaderText', fontSize=18, leading=22)),
                    logo
                ]]
                header_table = Table(header_data, colWidths=[13*cm, 4*cm])
                header_table.setStyle(TableStyle([
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
                ]))
                elements.append(header_table)
            except:
                # Fallback se logo não carregar
                if trecho == 'ambos':
                    elements.append(Paragraph('NIMBUS — Lista de Passageiros', title_style))
                else:
                    elements.append(Paragraph(f'NIMBUS — Lista de {trecho.upper()}', title_style))
                elements.append(Paragraph(f'Gerado em {data_geracao}', subtitle_style))
        else:
            if trecho == 'ambos':
                elements.append(Paragraph('NIMBUS — Lista de Passageiros', title_style))
            else:
                elements.append(Paragraph(f'NIMBUS — Lista de {trecho.upper()}', title_style))
            elements.append(Paragraph(f'Gerado em {data_geracao}', subtitle_style))
        
        # Linha separadora verde
        elements.append(Spacer(1, 0.3*cm))
        sep_table = Table([['']], colWidths=[17*cm])
        sep_table.setStyle(TableStyle([
            ('LINEABOVE', (0, 0), (-1, 0), 3, colors.HexColor('#10B981')),
        ]))
        elements.append(sep_table)
        elements.append(Spacer(1, 0.5*cm))
        
        def add_lista_section(inscricoes, trecho_nome):
            confirmados = [i for i in inscricoes if getattr(i, f'status_{trecho_nome}') == 'confirmado']
            espera = [i for i in inscricoes if getattr(i, f'status_{trecho_nome}') == 'lista_espera']
            total = len(inscricoes)
            
            # Stats boxes
            stats_data = [[
                Paragraph(f'<b>{len(confirmados)}</b><br/><font size="8" color="#71717A">CONFIRMADOS</font>', 
                          ParagraphStyle('Stat', fontSize=16, alignment=TA_CENTER, textColor=colors.HexColor('#059669'))),
                Paragraph(f'<b>{len(espera)}</b><br/><font size="8" color="#71717A">LISTA DE ESPERA</font>', 
                          ParagraphStyle('Stat', fontSize=16, alignment=TA_CENTER, textColor=colors.HexColor('#D97706'))),
                Paragraph(f'<b>{total}</b><br/><font size="8" color="#71717A">TOTAL</font>', 
                          ParagraphStyle('Stat', fontSize=16, alignment=TA_CENTER, textColor=colors.HexColor('#18181B'))),
            ]]
            stats_table = Table(stats_data, colWidths=[5.5*cm, 5.5*cm, 5.5*cm])
            stats_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, 0), colors.HexColor('#ECFDF5')),
                ('BACKGROUND', (1, 0), (1, 0), colors.HexColor('#FEFCE8')),
                ('BACKGROUND', (2, 0), (2, 0), colors.HexColor('#F4F4F5')),
                ('ROUNDEDCORNERS', [8, 8, 8, 8]),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
            ]))
            elements.append(stats_table)
            elements.append(Spacer(1, 0.5*cm))
            
            # Tabela de passageiros
            if inscricoes:
                data = [['#', 'Nome', 'Ponto', 'Status']]
                for idx, insc in enumerate(inscricoes, 1):
                    ponto = insc.ponto_ida if trecho_nome == 'ida' else insc.ponto_volta
                    status = getattr(insc, f'status_{trecho_nome}')
                    status_text = 'Confirmado' if status == 'confirmado' else 'Espera'
                    data.append([
                        str(idx), 
                        insc.perfil.nome_completo, 
                        ponto.nome if ponto else '-',
                        status_text
                    ])
                
                table = Table(data, colWidths=[1*cm, 9*cm, 5*cm, 2.5*cm])
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.white),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#71717A')),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 8),
                    ('FONTSIZE', (0, 1), (-1, -1), 10),
                    ('LINEBELOW', (0, 0), (-1, 0), 2, colors.HexColor('#E4E4E7')),
                    ('LINEBELOW', (0, 1), (-1, -1), 0.5, colors.HexColor('#F4F4F5')),
                    ('ALIGN', (0, 0), (0, -1), 'CENTER'),
                    ('ALIGN', (3, 0), (3, -1), 'CENTER'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('TOPPADDING', (0, 0), (-1, -1), 8),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#FAFAFA')]),
                ]))
                elements.append(table)
        
        # Adicionar seções
        if inscricoes_ida:
            if trecho == 'ambos':
                elements.append(Paragraph('IDA', heading_style))
            add_lista_section(inscricoes_ida, 'ida')
        
        if inscricoes_ida and inscricoes_volta:
            elements.append(Spacer(1, 1*cm))
        
        if inscricoes_volta:
            if trecho == 'ambos':
                elements.append(Paragraph('VOLTA', heading_style))
            add_lista_section(inscricoes_volta, 'volta')
        
        # Rodapé
        elements.append(Spacer(1, 1*cm))
        footer_sep = Table([['']], colWidths=[17*cm])
        footer_sep.setStyle(TableStyle([
            ('LINEABOVE', (0, 0), (-1, 0), 1, colors.HexColor('#E4E4E7')),
        ]))
        elements.append(footer_sep)
        elements.append(Spacer(1, 0.3*cm))
        elements.append(Paragraph(
            'Nimbus — Transporte Universitário',
            ParagraphStyle('Footer', parent=styles['Normal'], fontSize=9, textColor=colors.HexColor('#A1A1AA'), alignment=TA_CENTER)
        ))
        
        doc.build(elements)
        
        # Retornar PDF
        buffer.seek(0)
        filename = f'lista_{trecho}_{timezone.localdate().strftime("%Y%m%d")}.pdf'
        
        response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
