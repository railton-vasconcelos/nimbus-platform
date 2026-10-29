import io
import os
from django.conf import settings
from django.http import HttpResponse
from django.utils import timezone
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from core.models import Inscricao, ConfiguracaoOnibus


def gerar_pdf_lista_passageiros(trecho):
    """Gera e retorna um HttpResponse com o PDF da lista de passageiros para download direto."""
    trecho = (trecho or 'ambos').lower()
    if trecho not in ('ida', 'volta', 'ambos'):
        trecho = 'ambos'

    # Buscar dados
    inscricoes_ida = []
    inscricoes_volta = []

    if trecho in ('ida', 'ambos'):
        inscricoes_ida = list(
            Inscricao.objects.filter(status_ida__in=['confirmado', 'lista_espera'])
            .select_related('perfil', 'ponto_ida')
            .order_by('status_ida', 'ordem_chegada_ida', 'id')
        )

    if trecho in ('volta', 'ambos'):
        inscricoes_volta = list(
            Inscricao.objects.filter(status_volta__in=['confirmado', 'lista_espera'])
            .select_related('perfil', 'ponto_volta')
            .order_by('status_volta', 'ordem_chegada_volta', 'id')
        )

    # Obter logo do município
    config = ConfiguracaoOnibus.load()
    logo_path = None
    if config and config.logo_municipio:
        full_path = os.path.join(settings.MEDIA_ROOT, str(config.logo_municipio))
        if os.path.exists(full_path):
            logo_path = full_path

    # Criar PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )

    elements = []
    data_geracao = timezone.localtime().strftime("%d/%m/%Y %H:%M")

    # Header com logo
    if trecho == 'ambos':
        titulo = 'Lista de Passageiros'
    else:
        titulo = f'Lista de {trecho.upper()}'

    header_text = Paragraph(
        f'<b>NIMBUS — {titulo}</b><br/><font size="9" color="#71717A">Gerado em {data_geracao}</font>',
        ParagraphStyle('Header', fontSize=16, leading=20),
    )

    if logo_path:
        try:
            logo = Image(logo_path, width=3.5 * cm, height=3.5 * cm)
            header_table = Table([[header_text, logo]], colWidths=[12 * cm, 4 * cm])
            header_table.setStyle(
                TableStyle([
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
                ])
            )
            elements.append(header_table)
        except Exception:
            elements.append(header_text)
    else:
        elements.append(header_text)

    # Linha verde separadora
    elements.append(Spacer(1, 0.4 * cm))
    line = Table([['']], colWidths=[17 * cm])
    line.setStyle(TableStyle([('LINEBELOW', (0, 0), (-1, 0), 3, colors.HexColor('#10B981'))]))
    elements.append(line)
    elements.append(Spacer(1, 0.5 * cm))

    def add_section(inscricoes, trecho_nome):
        confirmados = [i for i in inscricoes if getattr(i, f'status_{trecho_nome}') == 'confirmado']
        espera = [i for i in inscricoes if getattr(i, f'status_{trecho_nome}') == 'lista_espera']
        total = len(inscricoes)

        # Stats
        stats_label_style = ParagraphStyle(
            'StatsLabel', fontSize=7, alignment=TA_CENTER, textColor=colors.HexColor('#71717A')
        )

        stats_data = [
            (
                Paragraph(
                    f'<b>{len(confirmados)}</b>',
                    ParagraphStyle('S1', fontSize=16, alignment=TA_CENTER, textColor=colors.HexColor('#059669')),
                ),
                Paragraph('CONFIRMADOS', stats_label_style),
            ),
            (
                Paragraph(
                    f'<b>{len(espera)}</b>',
                    ParagraphStyle('S2', fontSize=16, alignment=TA_CENTER, textColor=colors.HexColor('#D97706')),
                ),
                Paragraph('LISTA DE ESPERA', stats_label_style),
            ),
            (
                Paragraph(
                    f'<b>{total}</b>',
                    ParagraphStyle('S3', fontSize=16, alignment=TA_CENTER, textColor=colors.HexColor('#18181B')),
                ),
                Paragraph('TOTAL', stats_label_style),
            ),
        ]

        stat_tables = []
        bg_colors = ['#ECFDF5', '#FEFCE8', '#F4F4F5']
        for i, (num_p, label_p) in enumerate(stats_data):
            inner = Table([[num_p], [label_p]], colWidths=[5 * cm])
            inner.setStyle(
                TableStyle([
                    ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor(bg_colors[i])),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('TOPPADDING', (0, 0), (-1, -1), 8),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ])
            )
            stat_tables.append(inner)

        stats_row = Table([stat_tables], colWidths=[5.5 * cm, 5.5 * cm, 5.5 * cm])
        stats_row.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'MIDDLE')]))
        elements.append(stats_row)
        elements.append(Spacer(1, 0.5 * cm))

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
                    status_text,
                ])

            table = Table(data, colWidths=[0.8 * cm, 9 * cm, 5 * cm, 2 * cm])
            table.setStyle(
                TableStyle([
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 8),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#71717A')),
                    ('FONTSIZE', (0, 1), (-1, -1), 9),
                    ('LINEBELOW', (0, 0), (-1, 0), 2, colors.HexColor('#E4E4E7')),
                    ('LINEBELOW', (0, 1), (-1, -2), 0.5, colors.HexColor('#F4F4F5')),
                    ('ALIGN', (0, 0), (0, -1), 'CENTER'),
                    ('ALIGN', (3, 0), (3, -1), 'CENTER'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('TOPPADDING', (0, 0), (-1, -1), 6),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#FAFAFA')]),
                ])
            )
            elements.append(table)

    # Adicionar seções
    if inscricoes_ida:
        if trecho == 'ambos':
            elements.append(
                Paragraph('<b>IDA</b>', ParagraphStyle('Section', fontSize=14, spaceBefore=10, spaceAfter=10))
            )
        add_section(inscricoes_ida, 'ida')

    if inscricoes_ida and inscricoes_volta:
        elements.append(Spacer(1, 1 * cm))

    if inscricoes_volta:
        if trecho == 'ambos':
            elements.append(
                Paragraph('<b>VOLTA</b>', ParagraphStyle('Section', fontSize=14, spaceBefore=10, spaceAfter=10))
            )
        add_section(inscricoes_volta, 'volta')

    # Rodapé
    elements.append(Spacer(1, 1 * cm))
    footer_line = Table([['']], colWidths=[17 * cm])
    footer_line.setStyle(TableStyle([('LINEABOVE', (0, 0), (-1, 0), 1, colors.HexColor('#E4E4E7'))]))
    elements.append(footer_line)
    elements.append(Spacer(1, 0.3 * cm))
    elements.append(
        Paragraph(
            'Nimbus — Transporte Universitário',
            ParagraphStyle('Footer', fontSize=9, textColor=colors.HexColor('#A1A1AA'), alignment=TA_CENTER),
        )
    )

    doc.build(elements)

    buffer.seek(0)
    filename = f'lista_{trecho}_{timezone.localdate().strftime("%Y%m%d")}.pdf'

    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
