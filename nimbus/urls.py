"""
URL configuration for Nimbus.
"""

from django.contrib import admin
from django.urls import path, include
from django.views.static import serve
from django.conf import settings
import os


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

    # Django admin técnico
    path('django-admin/', admin.site.urls),

    # Apps
    path('', include('core.urls')),
    path('conta/', include('accounts.urls')),
    path('chamada/', include('attendance.urls')),
    path('admin-painel/', include('admin_panel.urls')),
    path('informes/', include('informes.urls')),
]
