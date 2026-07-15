from django.urls import path

from .views import (
    InformeBadgeFragment,
    InformeCriarView,
    InformeExcluirView,
    InformesListView,
    InformeMarcarLidoView,
)

app_name = 'informes'

urlpatterns = [
    path('', InformesListView.as_view(), name='informes_list'),
    path('criar/', InformeCriarView.as_view(), name='informe_criar'),
    path('<int:pk>/excluir/', InformeExcluirView.as_view(), name='informe_excluir'),
    path('<int:pk>/lido/', InformeMarcarLidoView.as_view(), name='informe_marcar_lido'),
    path('htmx/badge/', InformeBadgeFragment.as_view(), name='htmx_informe_badge'),
]
