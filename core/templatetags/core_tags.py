from django import template
from urllib.parse import urlencode

register = template.Library()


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
