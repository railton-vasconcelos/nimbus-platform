from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.views import View

from .models import Informe, InformeRead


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


class InformesListView(LoginRequiredMixin, View):
    """GET: lista informes ativos e marca todos como lidos para o usuário."""

    def get(self, request):
        informes = Informe.objects.filter(ativo=True)
        perfil = request.user.perfil
        is_admin = perfil.role == 'admin'

        # Marca todos os informes exibidos como lidos (bulk create, ignore conflicts)
        leituras = [
            InformeRead(perfil=perfil, informe=informe)
            for informe in informes
        ]
        InformeRead.objects.bulk_create(leituras, ignore_conflicts=True)

        return render(request, 'informes/list.html', {
            'informes': informes,
            'is_admin': is_admin,
            'show_navbar': True,
            'active_tab': 'informes',
        })


class InformeCriarView(AdminRequiredMixin, View):
    """POST: cria informe com titulo e conteudo do formulário."""

    def post(self, request):
        titulo = request.POST.get('titulo', '').strip()
        conteudo = request.POST.get('conteudo', '').strip()

        if titulo and conteudo:
            Informe.objects.create(
                titulo=titulo,
                conteudo=conteudo,
                autor=request.user.perfil,
            )

        return redirect('informes:informes_list')


class InformeExcluirView(AdminRequiredMixin, View):
    """POST: soft-delete (ativo=False)."""

    def post(self, request, pk):
        informe = get_object_or_404(Informe, pk=pk)
        informe.ativo = False
        informe.save(update_fields=['ativo'])
        return redirect('informes:informes_list')


class InformeBadgeFragment(LoginRequiredMixin, View):
    """GET: retorna contagem de informes não lidos como fragment HTMX."""

    def get(self, request):
        perfil = request.user.perfil
        total_ativos = Informe.objects.filter(ativo=True).count()
        total_lidos = InformeRead.objects.filter(
            perfil=perfil,
            informe__ativo=True,
        ).count()
        nao_lidos = total_ativos - total_lidos

        return render(request, 'informes/partials/badge.html', {
            'nao_lidos': nao_lidos,
        })
