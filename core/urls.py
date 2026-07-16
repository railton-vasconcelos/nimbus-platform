from django.urls import path
from . import views

urlpatterns = [
    path('', views.DashboardView.as_view(), name='dashboard'),
    path('inscricao/', views.InscricaoView.as_view(), name='inscricao'),
    path('inscricao/cancelar/<str:trecho>/', views.CancelTrechoView.as_view(), name='cancel_trecho'),
    path('passageiros/', views.PassageirosView.as_view(), name='passageiros'),
    path('htmx/status-panel/', views.StatusPanelFragment.as_view(), name='htmx_status_panel'),

    # API JSON para selects dinâmicos
    path('api/instituicoes/', views.InstituicoesJSON.as_view(), name='api_instituicoes'),
    path('api/cursos/', views.CursosJSON.as_view(), name='api_cursos'),

    # FAQ público
    path('guia/', views.FAQView.as_view(), name='faq'),
]
