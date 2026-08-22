from django import template

register = template.Library()


@register.filter
def get_item(dictionary, key):
    """Acessa item de dicionário no template: dict|get_item:key"""
    if dictionary is None:
        return None
    return dictionary.get(key)


@register.filter
def as_query_params(value, param_name):
    """
    Serializa uma lista de valores como query string repetida.
    Uso: {{ ponto_filter|as_query_params:'ponto' }}
    Resultado: ponto=1&ponto=2&ponto=3
    """
    if not value:
        return ''
    if isinstance(value, (list, tuple)):
        return '&'.join(f'{param_name}={v}' for v in value)
    return f'{param_name}={value}'
