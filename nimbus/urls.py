"""
URL configuration for Nimbus.
"""

from django.contrib import admin
from django.urls import path, include
from django.views.static import serve
from django.conf import settings
import os

from core.motorista import (
    MotoristaLoginView,
    MotoristaLogoutView,
    MotoristaPainelView,
    MotoristaChamadaView,
    MotoristaMarcarPresencaView,
    MotoristaContadoresFragment,
    MotoristaDownloadListaView,
)


def serve_sw(request):
    """Serve sw.js from root path so it has scope '/'."""
    from django.http import FileResponse
    sw_path = os.path.join(settings.BASE_DIR, 'static', 'js', 'sw.js')
    response = FileResponse(open(sw_path, 'rb'), content_type='application/javascript')
    response['Service-Worker-Allowed'] = '/'
    return response


urlpatterns = [
    # Service Worker na raiz (scope /)
    path('sw.js', serve_sw),

    # Termos de uso (público)
    path('termos/', lambda request: __import__('django.shortcuts', fromlist=['render']).render(request, 'termos.html', {'show_navbar': False}), name='termos'),

    # Django admin técnico
    path('django-admin/', admin.site.urls),

    # Painel do Motorista (acesso via senha, sem login)
    path('motorista/', MotoristaLoginView.as_view(), name='motorista_login'),
    path('motorista/logout/', MotoristaLogoutView.as_view(), name='motorista_logout'),
    path('motorista/painel/', MotoristaPainelView.as_view(), name='motorista_painel'),
    path('motorista/painel/<str:trecho>/', MotoristaChamadaView.as_view(), name='motorista_chamada'),
    path('motorista/marcar/<int:perfil_id>/<str:trecho>/', MotoristaMarcarPresencaView.as_view(), name='motorista_marcar_presenca'),
    path('motorista/htmx/contadores/<str:trecho>/', MotoristaContadoresFragment.as_view(), name='motorista_contadores'),
    path('motorista/lista/<str:trecho>/', MotoristaDownloadListaView.as_view(), name='motorista_download_lista'),

    # Apps
    path('', include('core.urls')),
    path('conta/', include('accounts.urls')),
    path('chamada/', include('attendance.urls')),
    path('admin-painel/', include('admin_panel.urls')),
    path('informes/', include('informes.urls')),
]

# Media (logo/favicon customizados) — servidos pelo Django em todos os ambientes.
# Volume pequeno e pouco acessado, não justifica configuração extra no Caddy.
urlpatterns += [
    path('media/<path:path>', serve, {'document_root': settings.MEDIA_ROOT}),
]
