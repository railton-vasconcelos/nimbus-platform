"""Context processors globais do Nimbus."""

from django.conf import settings


def vapid_public_key(request):
    """Push desativado — retorna chave vazia para não registrar subscriptions."""
    return {"VAPID_PUBLIC_KEY": ""}


def csp_nonce(request):
    """Injeta o CSP nonce gerado pelo middleware para uso em templates."""
    return {"csp_nonce": getattr(request, '_csp_nonce', '')}


def site_branding(request):
    """Injeta URLs da logo e favicon customizados (configurados pelo admin)."""
    from core.models import ConfiguracaoOnibus

    logo_url = ''
    favicon_url = ''
    try:
        config = ConfiguracaoOnibus.load()
        if config:
            if config.logo:
                logo_url = config.logo.url
            if config.favicon:
                favicon_url = config.favicon.url
    except Exception:
        pass

    return {"SITE_LOGO_URL": logo_url, "SITE_FAVICON_URL": favicon_url}
