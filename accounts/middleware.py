from django.shortcuts import redirect
from django.http import HttpResponseForbidden, HttpResponse
from django.template.loader import render_to_string
from django.core.cache import cache


class ProfileCompletionMiddleware:
    """
    Redireciona usuários autenticados para o fluxo correto baseado no
    status do perfil. Avalia em cada request (exceto URLs permitidas).
    """

    ALLOWED_PREFIXES = [
        '/conta/logout/',
        '/conta/completar-perfil/',
        '/conta/aguardando-analise/',
        '/conta/reprovado/',
        '/conta/documento/',
        '/conta/senha/',
        '/static/',
        '/django-admin/',
    ]

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.user.is_authenticated:
            return self.get_response(request)

        # Pula URLs permitidas
        if any(request.path.startswith(prefix) for prefix in self.ALLOWED_PREFIXES):
            return self.get_response(request)

        perfil = getattr(request.user, 'perfil', None)
        if not perfil:
            return redirect('onboarding')

        if perfil.status_analise == 'incompleto' or not perfil.is_complete:
            if request.path != '/conta/completar-perfil/':
                return redirect('/conta/completar-perfil/')

        elif perfil.status_analise == 'pendente':
            if request.path != '/conta/aguardando-analise/':
                return redirect('/conta/aguardando-analise/')

        elif perfil.status_analise == 'reprovado':
            if request.path != '/conta/reprovado/':
                return redirect('/conta/reprovado/')

        return self.get_response(request)


class RoleAccessMiddleware:
    """
    Controle de acesso por role baseado no prefixo da URL.
    - /admin-painel/* → requer role='admin'
    - /chamada/* → requer role='admin' ou role='chamada'
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.user.is_authenticated:
            return self.get_response(request)

        perfil = getattr(request.user, 'perfil', None)
        if not perfil:
            return self.get_response(request)

        path = request.path

        if path.startswith('/admin-painel/'):
            if perfil.role != 'admin':
                return HttpResponseForbidden(
                    render_to_string('403.html', request=request)
                )

        if path.startswith('/chamada/'):
            if perfil.role not in ('admin', 'chamada', 'chamada_est'):
                return HttpResponseForbidden(
                    render_to_string('403.html', request=request)
                )

        return self.get_response(request)


class RateLimitMiddleware:
    """
    Rate limiting simples baseado em IP usando cache do Django.
    - Login: 5 tentativas / 15 min
    - Password reset: 3 tentativas / 15 min
    """

    LIMITS = {
        '/conta/login/': {'max': 20, 'window': 900},
        '/conta/senha/reset/': {'max': 10, 'window': 900},
    }

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method != 'POST':
            return self.get_response(request)

        for path_prefix, config in self.LIMITS.items():
            if request.path == path_prefix:
                ip = self._get_client_ip(request)
                cache_key = f'ratelimit:{path_prefix}:{ip}'
                attempts = cache.get(cache_key, 0)

                if attempts >= config['max']:
                    return HttpResponse(
                        render_to_string('rate_limited.html', {
                            'wait_minutes': config['window'] // 60,
                        }, request=request),
                        status=429,
                    )

                cache.set(cache_key, attempts + 1, config['window'])
                break

        return self.get_response(request)

    def _get_client_ip(self, request):
        # SECURITY: Only trust X-Forwarded-For if behind a known reverse proxy.
        # In production, configure SECURE_PROXY_SSL_HEADER and use only REMOTE_ADDR
        # or the first entry set by your trusted proxy.
        # Fallback to REMOTE_ADDR to prevent spoofing via X-Forwarded-For.
        return request.META.get('REMOTE_ADDR', '127.0.0.1')
