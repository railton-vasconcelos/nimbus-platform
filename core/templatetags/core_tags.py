from django import template
from django.utils import timezone

register = template.Library()

DIAS_SEMANA = {
    1: 'Seg',
    2: 'Ter',
    3: 'Qua',
    4: 'Qui',
    5: 'Sex',
    6: 'Sáb',
    7: 'Dom',
}


@register.filter
def dia_semana(value):
    """Converte número do dia (1-7) para abreviação (Seg-Dom)."""
    try:
        return DIAS_SEMANA.get(int(value), '')
    except (ValueError, TypeError):
        return ''


@register.filter
def primeiro_nome(value):
    """Retorna apenas o primeiro nome."""
    if not value:
        return ''
    return value.split()[0]


@register.simple_tag
def saudacao():
    """Retorna saudação baseada no horário: Bom dia / Boa tarde / Boa noite."""
    hora = timezone.localtime().hour
    if hora < 12:
        return 'Bom dia'
    elif hora < 18:
        return 'Boa tarde'
    return 'Boa noite'
