"""Utility para envio de Web Push Notifications via pywebpush."""

import json
import logging

from pywebpush import webpush, WebPushException
from django.conf import settings

logger = logging.getLogger(__name__)


def send_push_notification(subscription_info, title, body):
    """
    Envia uma push notification para o subscription_info fornecido.

    Returns:
        True se enviou com sucesso, False caso contrário.
    """
    if not subscription_info:
        return False

    if not settings.VAPID_PRIVATE_KEY:
        logger.warning("VAPID_PRIVATE_KEY não configurada. Push não enviado.")
        return False

    try:
        webpush(
            subscription_info=subscription_info,
            data=json.dumps({"title": title, "body": body}),
            vapid_private_key=settings.VAPID_PRIVATE_KEY,
            vapid_claims={"sub": f"mailto:{settings.VAPID_EMAIL}"},
        )
        return True
    except WebPushException as e:
        logger.error(f"Erro ao enviar push: {e}")
        return False


def send_push_to_all(title, body, queryset=None):
    """Envia push para todos os perfis com subscription ativa."""
    from accounts.models import Perfil

    if queryset is None:
        queryset = Perfil.objects.filter(
            push_subscription__isnull=False,
            status_analise__in=['aprovado', 'aprovado_prov'],
        )

    sent = 0
    for perfil in queryset:
        if send_push_notification(perfil.push_subscription, title, body):
            sent += 1
    return sent


def send_push_to_perfil(perfil, title, body):
    """Envia push para um perfil específico."""
    return send_push_notification(perfil.push_subscription, title, body)
