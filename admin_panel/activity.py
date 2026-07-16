"""Utilitário leve para registrar atividades no sistema."""

from .models import ActivityLog


def log_activity(tipo, descricao, perfil=None, ip=None):
    """Registra atividade de forma fire-and-forget."""
    try:
        ActivityLog.objects.create(
            tipo=tipo,
            descricao=descricao[:300],
            perfil=perfil,
            ip=ip,
        )
    except Exception:
        pass
