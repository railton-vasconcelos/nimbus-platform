from django.urls import path
from . import views

urlpatterns = [
    path('', views.ChamadaView.as_view(), name='chamada'),
    path('marcar/<int:perfil_id>/<str:trecho>/', views.MarcarPresencaView.as_view(), name='marcar_presenca'),
    path('consolidar/<str:trecho>/', views.ConsolidarChamadaView.as_view(), name='consolidar'),
]
