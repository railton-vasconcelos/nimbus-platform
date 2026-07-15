"""Context processors globais do Nimbus."""

from django.conf import settings


def vapid_public_key(request):
    """Injeta VAPID_PUBLIC_KEY em todos os templates."""
    return {"VAPID_PUBLIC_KEY": settings.VAPID_PUBLIC_KEY}


def csp_nonce(request):
    """Injeta o CSP nonce gerado pelo middleware para uso em templates."""
    return {"csp_nonce": getattr(request, '_csp_nonce', '')}
