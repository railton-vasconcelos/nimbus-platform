import json

from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.db import transaction
from django.http import JsonResponse
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin

from .forms import RegisterForm, LoginForm, ProfileForm, ProfileEditForm
from .validators import save_upload
from .models import Perfil
from attendance.services import PunishmentEngine


class AuthPageView(View):
    """
    Tela unificada de login/registro com tabs (reproduz o design do FlutterFlow).
    GET: mostra formulários vazios
    """

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('/')
        context = {
            'login_form': LoginForm(),
            'register_form': RegisterForm(),
        }
        return render(request, 'accounts/login.html', context)


class LoginView(View):
    """POST de login."""

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('/')
        return render(request, 'accounts/login.html', {
            'login_form': LoginForm(),
            'register_form': RegisterForm(),
        })

    def post(self, request):
        login_form = LoginForm(request.POST)
        if login_form.is_valid():
            user = login_form.cleaned_data['user']
            login(request, user)
            return redirect('/')

        return render(request, 'accounts/login.html', {
            'login_form': login_form,
            'register_form': RegisterForm(),
        })


class RegisterView(View):
    """POST de registro."""

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('/')
        return render(request, 'accounts/login.html', {
            'login_form': LoginForm(),
            'register_form': RegisterForm(),
            'active_tab_auth': 'register',
        })

    @transaction.atomic
    def post(self, request):
        register_form = RegisterForm(request.POST)
        if register_form.is_valid():
            email = register_form.cleaned_data['email']
            password = register_form.cleaned_data['password']

            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
            )

            login(request, user)
            messages.success(request, 'Conta criada! Complete seu perfil.')
            return redirect('/')

        return render(request, 'accounts/login.html', {
            'login_form': LoginForm(),
            'register_form': register_form,
            'active_tab_auth': 'register',
        })


class LogoutView(View):
    """Logout via POST only (GET redirects to home if authenticated, login if not)."""

    def get(self, request):
        # SECURITY: Don't log out on GET to prevent CSRF logout via <img> tags
        if request.user.is_authenticated:
            return redirect('/')
        return redirect('login')

    def post(self, request):
        logout(request)
        return redirect('login')


class OnboardingView(LoginRequiredMixin, View):
    """Formulário de completar perfil com upload de documentos."""

    def get(self, request):
        perfil = request.user.perfil
        # Pré-preenche se tem dados (caso de reenvio)
        initial = {}
        if perfil.nome_completo:
            initial['nome_completo'] = perfil.nome_completo
        if perfil.cpf:
            # Formata CPF com máscara para exibição
            cpf = perfil.cpf
            initial['cpf'] = f'{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}'
        if perfil.instituicao:
            initial['instituicao'] = perfil.instituicao
        if perfil.curso:
            initial['curso'] = perfil.curso
        if perfil.ano_ingresso:
            initial['ano_ingresso'] = str(perfil.ano_ingresso)
        if perfil.ano_formatura:
            initial['ano_formatura'] = str(perfil.ano_formatura)

        form = ProfileForm(initial=initial)

        # Se reprovado, arquivos não são required (pode ter já)
        is_resubmit = perfil.status_analise == 'reprovado'

        return render(request, 'accounts/onboarding.html', {
            'form': form,
            'perfil': perfil,
            'is_resubmit': is_resubmit,
            'show_navbar': False,
        })

    @transaction.atomic
    def post(self, request):
        perfil = request.user.perfil
        is_resubmit = perfil.status_analise == 'reprovado'

        form = ProfileForm(request.POST, request.FILES)

        # Se reenvio e já tem docs, não exige novos uploads
        if is_resubmit:
            if not request.FILES.get('rg_file') and perfil.rg_url:
                form.fields['rg_file'].required = False
            if not request.FILES.get('matricula_file') and perfil.matricula_url:
                form.fields['matricula_file'].required = False

        if form.is_valid():
            # Verifica CPF único (excluindo o próprio)
            cpf_clean = form.cleaned_data['cpf']
            existing = Perfil.objects.filter(cpf=cpf_clean).exclude(pk=perfil.pk).first()
            if existing:
                form.add_error('cpf', 'Este CPF já está cadastrado por outro usuário.')
                return render(request, 'accounts/onboarding.html', {
                    'form': form, 'perfil': perfil, 'is_resubmit': is_resubmit, 'show_navbar': False,
                })

            # Salva dados
            perfil.nome_completo = form.cleaned_data['nome_completo']
            perfil.cpf = cpf_clean
            perfil.instituicao = form.cleaned_data['instituicao']
            perfil.curso = form.cleaned_data['curso']
            perfil.ano_ingresso = form.cleaned_data['ano_ingresso']
            perfil.ano_formatura = form.cleaned_data['ano_formatura']

            # Upload de documentos
            if request.FILES.get('rg_file'):
                perfil.rg_url = save_upload(request.FILES['rg_file'])
            if request.FILES.get('matricula_file'):
                perfil.matricula_url = save_upload(request.FILES['matricula_file'])

            # Atualiza status
            perfil.status_analise = 'pendente'
            perfil.motivo_rejeicao = ''
            perfil.save()

            messages.success(request, 'Perfil enviado para análise!')
            return redirect('/conta/aguardando-analise/')

        return render(request, 'accounts/onboarding.html', {
            'form': form, 'perfil': perfil, 'is_resubmit': is_resubmit, 'show_navbar': False,
        })


class ProfileView(LoginRequiredMixin, View):
    """Visualização do perfil do aluno."""

    def get(self, request):
        perfil = request.user.perfil
        faltas_ativas = PunishmentEngine.get_faltas_ativas(perfil).count()
        punicao_ativa = PunishmentEngine.get_punicao_ativa(perfil)

        return render(request, 'accounts/profile.html', {
            'perfil': perfil,
            'faltas_ativas': faltas_ativas,
            'punicao_ativa': punicao_ativa,
            'show_navbar': True,
            'active_tab': 'perfil',
        })


class ServeDocumentView(LoginRequiredMixin, View):
    """Serve documentos protegidos (RG, matrícula) com verificação de ownership."""

    def get(self, request, filename):
        import os
        from pathlib import Path
        from django.http import FileResponse, Http404, HttpResponseForbidden
        from django.conf import settings

        perfil = request.user.perfil

        # SECURITY: Reject any path traversal attempts (../, /, etc.)
        if '..' in filename or '/' in filename or '\\' in filename:
            raise Http404

        # SECURITY: Validate filename is a simple basename (no directory components)
        if filename != os.path.basename(filename):
            raise Http404

        # Verifica ownership ou admin
        is_owner = (perfil.rg_url == filename or perfil.matricula_url == filename)
        is_admin = perfil.role == 'admin'

        if not is_owner and not is_admin:
            return HttpResponseForbidden()

        filepath = Path(settings.UPLOAD_DIR) / filename

        # SECURITY: Resolve and verify the path is within UPLOAD_DIR
        try:
            filepath = filepath.resolve(strict=True)
        except (OSError, ValueError):
            raise Http404

        upload_dir = Path(settings.UPLOAD_DIR).resolve()
        if not str(filepath).startswith(str(upload_dir)):
            raise Http404

        return FileResponse(open(filepath, 'rb'))


class ProfileEditView(LoginRequiredMixin, View):
    """Edição de instituição e curso via HTMX (não altera status_analise)."""

    def get(self, request):
        perfil = request.user.perfil
        if perfil.status_analise != 'aprovado':
            from django.http import HttpResponseForbidden
            return HttpResponseForbidden()

        form = ProfileEditForm(initial={
            'instituicao': perfil.instituicao,
            'curso': perfil.curso,
        })
        return render(request, 'accounts/partials/profile_edit_form.html', {
            'form': form,
        })

    def post(self, request):
        perfil = request.user.perfil
        if perfil.status_analise != 'aprovado':
            from django.http import HttpResponseForbidden
            return HttpResponseForbidden()

        form = ProfileEditForm(request.POST)
        if form.is_valid():
            perfil.instituicao = form.cleaned_data['instituicao']
            perfil.curso = form.cleaned_data['curso']
            perfil.save(update_fields=['instituicao', 'curso', 'updated_at'])

            return render(request, 'accounts/partials/profile_academic_section.html', {
                'perfil': perfil,
            })

        return render(request, 'accounts/partials/profile_edit_form.html', {
            'form': form,
        })


class SavePushSubscriptionView(LoginRequiredMixin, View):
    """Salva a push subscription do navegador no perfil do usuário."""

    def post(self, request):
        try:
            data = json.loads(request.body)
            # Valida campos mínimos
            if not data.get("endpoint") or not data.get("keys"):
                return JsonResponse({"ok": False}, status=400)
            perfil = request.user.perfil
            perfil.push_subscription = data
            perfil.save(update_fields=["push_subscription", "updated_at"])
            return JsonResponse({"ok": True})
        except (json.JSONDecodeError, Exception):
            return JsonResponse({"ok": False}, status=400)
