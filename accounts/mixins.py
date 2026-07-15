from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponseForbidden
from django.template.loader import render_to_string

import time as _time


class AdminRequiredMixin(LoginRequiredMixin):
    """Mixin que restringe acesso a usuários com role admin."""

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            perfil = getattr(request.user, 'perfil', None)
            if not perfil or perfil.role != 'admin':
                return HttpResponseForbidden(
                    render_to_string('403.html', request=request)
                )
        return super().dispatch(request, *args, **kwargs)


class ApprovedRequiredMixin(LoginRequiredMixin):
    """Mixin que restringe acesso a alunos com status aprovado."""

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            perfil = getattr(request.user, 'perfil', None)
            if not perfil or perfil.status_analise != 'aprovado':
                return HttpResponseForbidden(
                    render_to_string('403.html', request=request)
                )
        return super().dispatch(request, *args, **kwargs)


class RecentAuthRequiredMixin(LoginRequiredMixin):
    """
    Mixin que exige re-autenticação para ações destrutivas.
    Verifica se o login ocorreu há menos de 15 minutos.
    Caso contrário, redireciona para /conta/confirmar-senha/.
    Após confirmar a senha, redireciona de volta à página de origem (referer).
    """

    REAUTH_WINDOW = 15 * 60  # 15 minutos

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            auth_time = request.session.get('_auth_time', 0)
            if (_time.time() - auth_time) > self.REAUTH_WINDOW:
                # Usa o HTTP_REFERER (a página com o botão) como destino pós-confirmação
                referer = request.META.get('HTTP_REFERER', '/')
                request.session['_reauth_next'] = referer
                from django.shortcuts import redirect
                return redirect('confirm_password')
        return super().dispatch(request, *args, **kwargs)
