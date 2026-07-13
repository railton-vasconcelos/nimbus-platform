from functools import wraps
from django.http import HttpResponseForbidden
from django.template.loader import render_to_string


def role_required(*roles):
    """Decorator que restringe acesso a views por role do perfil."""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            perfil = getattr(request.user, 'perfil', None)
            if not perfil or perfil.role not in roles:
                return HttpResponseForbidden(
                    render_to_string('403.html', request=request)
                )
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator


def approved_required(view_func):
    """Decorator que restringe acesso a alunos com status 'aprovado'."""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        perfil = getattr(request.user, 'perfil', None)
        if not perfil or perfil.status_analise != 'aprovado':
            return HttpResponseForbidden(
                render_to_string('403.html', request=request)
            )
        return view_func(request, *args, **kwargs)
    return _wrapped_view
