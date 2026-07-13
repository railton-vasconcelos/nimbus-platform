"""
URL configuration for Nimbus.
"""

from django.contrib import admin
from django.urls import path, include


urlpatterns = [
    # Django admin técnico
    path('django-admin/', admin.site.urls),

    # Apps
    path('', include('core.urls')),
    path('conta/', include('accounts.urls')),
    # path('chamada/', include('attendance.urls')),
    # path('admin-painel/', include('admin_panel.urls')),
    # path('informes/', include('informes.urls')),
]
