"""
Utility para envio de Web Push Notifications.

DESATIVADO — o sistema de push não funciona corretamente e está desabilitado.
As funções permanecem como no-ops para não quebrar chamadas existentes.
"""


def send_push_notification(subscription_info, title, body):
    """Desativado."""
    return False


def send_push_to_all(title, body, queryset=None):
    """Desativado."""
    return 0


def send_push_to_perfil(perfil, title, body):
    """Desativado."""
    return False
