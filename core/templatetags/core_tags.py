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


@register.filter
def as_query_params(value, param_name):
    """
    Serializa uma lista de valores como query string repetida.
    Uso: {{ ponto_filter|as_query_params:'ponto' }}
    Resultado: ponto=1&ponto=2&ponto=3
    Evita o bug de usar {{ lista }} direto na URL, que renderiza ['1','2'].
    """
    if not value:
        return ''
    if isinstance(value, (list, tuple)):
        return '&'.join(f'{param_name}={v}' for v in value)
    return f'{param_name}={value}'


@register.filter
def get_item(dictionary, key):
    """
    Acessa um item de dicionário no template usando chave dinâmica.
    Uso: {{ chamadas|get_item:perfil_id }}
    """
    if dictionary is None:
        return None
    return dictionary.get(key)


@register.simple_tag
def query_string(trecho='', ponto_filter=None, busca='', extra=''):
    """
    Constrói uma query string completa para as views de passageiros/chamada.
    Uso: {% query_string trecho=trecho ponto_filter=ponto_filter busca=busca %}
    Resultado: ?trecho=ida&ponto=1&ponto=2&q=nome
    """
    params = []
    if trecho:
        params.append(f'trecho={trecho}')
    if ponto_filter:
        for p in ponto_filter:
            params.append(f'ponto={p}')
    if busca:
        from urllib.parse import quote
        params.append(f'q={quote(busca)}')
    if extra:
        params.append(extra)
    return '?' + '&'.join(params) if params else ''
