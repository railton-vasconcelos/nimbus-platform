from django.urls import path
from . import views

urlpatterns = [
    path('', views.ChamadaView.as_view(), name='chamada'),
    path('marcar/<int:perfil_id>/<str:trecho>/', views.MarcarPresencaView.as_view(), name='marcar_presenca'),
    path('consolidar/<str:trecho>/', views.ConsolidarChamadaView.as_view(), name='consolidar'),
    path('desconsolidar/<str:trecho>/', views.DesconsolidarChamadaView.as_view(), name='desconsolidar'),

    # HTMX fragments
    path('htmx/lista/<str:trecho>/', views.ChamadaListFragment.as_view(), name='htmx_chamada_list'),
    path('htmx/counters/<str:trecho>/', views.ChamadaCountersFragment.as_view(), name='htmx_chamada_counters'),
]
