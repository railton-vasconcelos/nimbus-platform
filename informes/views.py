from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.views import View

from accounts.mixins import AdminRequiredMixin
from django.contrib.auth.mixins import LoginRequiredMixin
from .models import Informe, InformeRead


class InformesListView(LoginRequiredMixin, View):
    """GET: lista informes ativos e marca todos como lidos para o usuário."""

    def get(self, request):
        informes = Informe.objects.filter(ativo=True)
        perfil = request.user.perfil
        is_admin = perfil.role == 'admin'

        return render(request, 'informes/list.html', {
            'informes': informes,
            'is_admin': is_admin,
            'show_navbar': True,
            'active_tab': 'informes',
        })


class InformeCriarView(AdminRequiredMixin, View):
    """POST: cria informe com titulo e conteudo do formulário."""

    MAX_TITULO_LENGTH = 200
    MAX_CONTEUDO_LENGTH = 5000

    def post(self, request):
        titulo = request.POST.get('titulo', '').strip()[:self.MAX_TITULO_LENGTH]
        conteudo = request.POST.get('conteudo', '').strip()[:self.MAX_CONTEUDO_LENGTH]
        prioridade = request.POST.get('prioridade', 'normal')
        if prioridade not in ('normal', 'importante', 'urgente'):
            prioridade = 'normal'

        if titulo and conteudo:
            Informe.objects.create(
                titulo=titulo,
                conteudo=conteudo,
                prioridade=prioridade,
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


class InformeMarcarLidoView(LoginRequiredMixin, View):
    """POST: marca um informe como lido para o usuário logado."""

    def post(self, request, pk):
        from .models import InformeRead
        informe = get_object_or_404(Informe, pk=pk, ativo=True)
        InformeRead.objects.get_or_create(perfil=request.user.perfil, informe=informe)
        return redirect('/')
