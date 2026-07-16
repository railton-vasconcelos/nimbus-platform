import logging
import os

from django.shortcuts import redirect
from django.http import HttpResponseForbidden, HttpResponse
from django.template.loader import render_to_string
from django.core.cache import cache

security_logger = logging.getLogger('nimbus.security')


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
        '/conta/confirmar-senha/',
        '/conta/verificar-email/',
        '/static/',
        '/django-admin/',
        '/api/instituicoes/',
        '/api/cursos/',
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
            if request.path != '/conta/completar-perfil/':
                return redirect('onboarding')
            return self.get_response(request)

        # Admins nunca são bloqueados pelo fluxo de perfil
        if perfil.role == 'admin':
            return self.get_response(request)

        if perfil.status_analise == 'incompleto' or not perfil.is_complete:
            if request.path != '/conta/completar-perfil/':
                return redirect('/conta/completar-perfil/')

        elif perfil.status_analise == 'pendente':
            if request.path != '/conta/aguardando-analise/':
                return redirect('/conta/aguardando-analise/')

        elif perfil.status_analise == 'reprovado':
            if request.path != '/conta/reprovado/':
                return redirect('/conta/reprovado/')

        # 'aprovado' e 'aprovado_prov' passam direto
        return self.get_response(request)


class RoleAccessMiddleware:
    """
    Controle de acesso por role baseado no prefixo da URL.
    - /admin-painel/* → requer role='admin'
    - /chamada/* → requer role='admin' ou role='chamada'
    - /django-admin/* → bloqueado em produção (exceto IPs permitidos)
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


class DjangoAdminRestrictionMiddleware:
    """
    Bloqueia acesso a /django-admin/ em produção exceto para IPs em ADMIN_ALLOWED_IPS.
    Se ADMIN_ALLOWED_IPS não estiver configurado, bloqueia totalmente.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from django.conf import settings
        if settings.DEBUG:
            return self.get_response(request)

        if not request.path.startswith('/django-admin/'):
            return self.get_response(request)

        # Verificar IP contra whitelist
        allowed_ips = os.environ.get('ADMIN_ALLOWED_IPS', '').strip()
        if not allowed_ips:
            from django.http import Http404
            raise Http404

        allowed_list = [ip.strip() for ip in allowed_ips.split(',') if ip.strip()]
        client_ip = self._get_client_ip(request)

        if client_ip not in allowed_list:
            from django.http import Http404
            raise Http404

        return self.get_response(request)

    def _get_client_ip(self, request):
        real_ip = request.META.get('HTTP_X_REAL_IP', '').strip()
        if real_ip:
            return real_ip
        xff = request.META.get('HTTP_X_FORWARDED_FOR', '')
        if xff:
            ips = [ip.strip() for ip in xff.split(',') if ip.strip()]
            if ips:
                return ips[-1]
        return request.META.get('REMOTE_ADDR', '127.0.0.1')


class RateLimitMiddleware:
    """
    Rate limiting baseado em IP usando cache do Django.
    - Login: 5 tentativas / 15 min
    - Registro: 3 tentativas / 15 min
    - Password reset: 3 tentativas / 15 min
    """

    LIMITS = {
        '/conta/login/': {'max': 5, 'window': 900},
        '/conta/registro/': {'max': 3, 'window': 900},
        '/conta/senha/reset/': {'max': 3, 'window': 900},
        '/django-admin/login/': {'max': 5, 'window': 900},
        '/conta/push/subscribe/': {'max': 5, 'window': 60},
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
                    security_logger.warning(
                        'Rate limit atingido: path=%s ip=%s attempts=%d',
                        path_prefix, ip, attempts
                    )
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
        """
        Extrai o IP real do cliente.

        Em produção (atrás do Caddy), usa o ÚLTIMO IP do X-Forwarded-For,
        que é o adicionado pelo reverse proxy confiável. O primeiro IP pode
        ser spoofado pelo cliente.

        Se o Caddy seta X-Real-IP, usa esse diretamente.
        """
        from django.conf import settings
        if not settings.DEBUG:
            # Preferir X-Real-IP se setado pelo Caddy
            real_ip = request.META.get('HTTP_X_REAL_IP', '').strip()
            if real_ip:
                return real_ip

            # Fallback: último IP do X-Forwarded-For (adicionado pelo proxy)
            xff = request.META.get('HTTP_X_FORWARDED_FOR', '')
            if xff:
                # O último IP é o adicionado pelo Caddy (confiável)
                ips = [ip.strip() for ip in xff.split(',') if ip.strip()]
                if ips:
                    return ips[-1]

        return request.META.get('REMOTE_ADDR', '127.0.0.1')


class CSPNonceMiddleware:
    """
    Gera um nonce CSP aleatório por request e injeta o header
    Content-Security-Policy com script-src usando nonce.
    Em produção, substitui o CSP do Caddy (que usa unsafe-inline).
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        import secrets
        nonce = secrets.token_urlsafe(16)
        request._csp_nonce = nonce

        response = self.get_response(request)

        # Apenas em produção — em dev o Caddy não está presente
        from django.conf import settings
        if not settings.DEBUG:
            csp = (
                f"default-src 'self'; "
                f"script-src 'self' 'unsafe-inline' 'nonce-{nonce}' https://cdn.tailwindcss.com https://unpkg.com https://cdn.jsdelivr.net; "
                f"style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
                f"img-src 'self' data: blob:; "
                f"connect-src 'self'; "
                f"font-src 'self' https://fonts.gstatic.com; "
                f"frame-ancestors 'none'; "
                f"base-uri 'self'; "
                f"form-action 'self'"
            )
            response['Content-Security-Policy'] = csp

        return response
