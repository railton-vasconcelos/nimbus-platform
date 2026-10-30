import json
import logging

from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.db import models, transaction
from django.http import JsonResponse
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import PasswordResetView as DjangoPasswordResetView

from .forms import RegisterForm, LoginForm, ProfileForm, ProfileEditForm
from .services import save_upload
from .models import Perfil
from attendance.services import PunishmentEngine

security_logger = logging.getLogger('nimbus.security')
logger = logging.getLogger(__name__)


class CustomPasswordResetView(DjangoPasswordResetView):
    """
    Password reset customizado.

    Usa settings.SITE_URL para montar o domínio do link em vez do Host
    header da requisição — evita links quebrados (ex: com porta :80)
    quando a requisição passa por proxies que reescrevem o Host.
    Envio do email é feito em thread separada para não travar a resposta.
    """

    html_email_template_name = 'emails/password_reset.html'

    def form_valid(self, form):
        import threading
        from django.conf import settings
        from urllib.parse import urlparse

        parsed = urlparse(settings.SITE_URL)
        domain = parsed.netloc or parsed.path
        use_https = parsed.scheme == 'https'

        opts = {
            'use_https': use_https,
            'domain_override': domain,
            'token_generator': self.token_generator,
            'from_email': self.from_email,
            'email_template_name': self.email_template_name,
            'subject_template_name': self.subject_template_name,
            'request': self.request,
            'html_email_template_name': self.html_email_template_name,
            'extra_email_context': self.extra_email_context,
        }

        # Envia em thread separada para não bloquear a resposta
        threading.Thread(target=form.save, kwargs=opts, daemon=True).start()
        return super(DjangoPasswordResetView, self).form_valid(form)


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
            request.session['_auth_time'] = int(__import__('time').time())

            # Se conta estava em processo de exclusão, cancelar
            perfil = getattr(user, 'perfil', None)
            if perfil and perfil.exclusao_solicitada_em:
                perfil.exclusao_solicitada_em = None
                perfil.exclusao_motivo = ''
                perfil.save(update_fields=['exclusao_solicitada_em', 'exclusao_motivo', 'updated_at'])
                from admin_panel.activity import log_activity
                log_activity('admin_action', f'{perfil.nome_completo} recuperou conta (cancelou exclusão ao logar).', perfil=perfil)

            # Activity log
            from admin_panel.activity import log_activity
            log_activity('login', f'{user.email} logou.', perfil=perfil, ip=self._get_client_ip(request))

            return redirect('/')

        # Log failed login attempt
        email = request.POST.get('email', '').lower()
        ip = self._get_client_ip(request)
        security_logger.warning(
            'Login falho: email=%s ip=%s', email, ip
        )

        return render(request, 'accounts/login.html', {
            'login_form': login_form,
            'register_form': RegisterForm(),
        })

    def _get_client_ip(self, request):
        from django.conf import settings
        if not settings.DEBUG:
            real_ip = request.META.get('HTTP_X_REAL_IP', '').strip()
            if real_ip:
                return real_ip
            xff = request.META.get('HTTP_X_FORWARDED_FOR', '')
            if xff:
                ips = [ip.strip() for ip in xff.split(',') if ip.strip()]
                if ips:
                    return ips[-1]
        return request.META.get('REMOTE_ADDR', '127.0.0.1')


class RegisterView(View):
    """POST de registro — cria conta inativa e envia e-mail de verificação."""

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

            # Verificar se e-mail já existe (sem revelar ao usuário)
            existing_user = User.objects.filter(email=email).first()
            if existing_user:
                # Enviar e-mail diferenciado dizendo que já tem conta
                self._send_existing_account_email(existing_user)
            else:
                # Criar conta inativa
                user = User.objects.create_user(
                    username=email,
                    email=email,
                    password=password,
                    is_active=False,
                )
                # Criar token de verificação e enviar e-mail
                self._send_verification_email(user)

            # SEMPRE redireciona para a mesma tela (previne enumeração)
            return redirect('email_verification_sent')

        return render(request, 'accounts/login.html', {
            'login_form': LoginForm(),
            'register_form': register_form,
            'active_tab_auth': 'register',
        })

    def _send_verification_email(self, user):
        from .models import EmailVerificationToken
        from .services import send_html_email
        from django.conf import settings

        token = EmailVerificationToken.objects.create(user=user)
        verify_url = f'{settings.SITE_URL}/conta/verificar-email/{token.token}/'

        plain_text = (
            f'Olá! Confirme seu cadastro no Nimbus clicando no link abaixo:\n\n'
            f'{verify_url}\n\n'
            f'Este link expira em 24 horas.\n\n'
            f'Se você não criou esta conta, ignore este e-mail.'
        )
        send_html_email(
            subject='Nimbus — Verifique seu e-mail',
            template_name='emails/verification.html',
            context={'verify_url': verify_url, 'user_email': user.email},
            recipient_list=[user.email],
            plain_text=plain_text,
        )

    def _send_existing_account_email(self, user):
        from .services import send_html_email

        send_html_email(
            subject='Nimbus — Tentativa de registro',
            template_name='emails/verification.html',
            context={'verify_url': '', 'user_email': user.email},
            recipient_list=[user.email],
            plain_text=(
                f'Alguém tentou criar uma conta com este e-mail no Nimbus, '
                f'mas você já possui cadastro.\n\n'
                f'Se foi você, use "Esqueci minha senha" para recuperar o acesso.\n'
                f'Se não foi você, ignore este e-mail.'
            ),
        )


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
    """Formulário de completar perfil com upload de documentos dinâmicos."""

    def get(self, request):
        from core.models import TipoDocumento
        perfil = request.user.perfil
        # Pré-preenche se tem dados (caso de reenvio)
        initial = {}
        if perfil.nome_civil:
            initial['nome_completo'] = perfil.nome_civil
        if perfil.cpf:
            # Formata CPF com máscara para exibição
            cpf = perfil.cpf
            initial['cpf'] = f'{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}'
        if perfil.instituicao:
            initial['instituicao'] = perfil.instituicao
        if perfil.curso:
            initial['curso'] = perfil.curso
        if perfil.ano_ingresso:
            initial['ano_ingresso'] = perfil.ano_ingresso
        if perfil.ano_formatura:
            initial['ano_formatura'] = perfil.ano_formatura
        if perfil.whatsapp:
            initial['whatsapp'] = perfil.whatsapp

        form = ProfileForm(initial=initial)

        # Se reprovado, arquivos não são required (pode ter já)
        is_resubmit = perfil.status_analise == 'reprovado'

        # Documentos dinâmicos exigidos para este perfil
        tipos_doc = TipoDocumento.objects.filter(ativo=True, obrigatorio=True)
        tipos_exigidos = [t for t in tipos_doc if perfil._documento_exigido(t)]

        # Documentos já enviados
        from .models import DocumentoAluno
        user_docs = list(DocumentoAluno.objects.filter(perfil=perfil))
        docs_existentes = {da.tipo_documento_id: da for da in user_docs}
        docs_count = {}
        for da in user_docs:
            docs_count[da.tipo_documento_id] = docs_count.get(da.tipo_documento_id, 0) + 1

        tipos_exigidos_data = []
        for t in tipos_exigidos:
            cnt = docs_count.get(t.pk, 0)
            tipos_exigidos_data.append({
                'tipo': t,
                'tem_doc': cnt > 0,
                'doc_count': cnt,
            })

        return render(request, 'accounts/onboarding.html', {
            'form': form,
            'perfil': perfil,
            'is_resubmit': is_resubmit,
            'tipos_exigidos': tipos_exigidos,
            'tipos_exigidos_data': tipos_exigidos_data,
            'docs_existentes': docs_existentes,
            'docs_count': docs_count,
            'show_navbar': False,
        })

    @transaction.atomic
    def post(self, request):
        from core.models import TipoDocumento
        from .models import DocumentoAluno
        from .validators import validate_upload_dynamic

        perfil = request.user.perfil
        is_resubmit = perfil.status_analise == 'reprovado'

        form = ProfileForm(request.POST, request.FILES)

        # Dynamic documents — remove rg_file and matricula_file requirement from form
        # since we now handle docs dynamically
        if 'rg_file' in form.fields:
            form.fields['rg_file'].required = False
        if 'matricula_file' in form.fields:
            form.fields['matricula_file'].required = False

        if form.is_valid():
            # Verifica CPF único (excluindo o próprio)
            cpf_clean = form.cleaned_data['cpf']
            existing = Perfil.objects.filter(cpf=cpf_clean).exclude(pk=perfil.pk).first()
            if existing:
                form.add_error('cpf', 'Não foi possível utilizar este CPF. Se você já possui cadastro, use "Esqueci minha senha" na tela de login. Caso não lembre o email, entre em contato com a comissão.')
                tipos_doc = TipoDocumento.objects.filter(ativo=True, obrigatorio=True)
                tipos_exigidos = [t for t in tipos_doc if perfil._documento_exigido(t)]
                docs_existentes = {da.tipo_documento_id: da for da in DocumentoAluno.objects.filter(perfil=perfil)}
                return render(request, 'accounts/onboarding.html', {
                    'form': form, 'perfil': perfil, 'is_resubmit': is_resubmit,
                    'tipos_exigidos': tipos_exigidos, 'docs_existentes': docs_existentes,
                    'show_navbar': False,
                })

            # Salva dados
            perfil.nome_completo = form.cleaned_data['nome_completo']
            perfil.cpf = cpf_clean
            perfil.instituicao = form.cleaned_data['instituicao']
            perfil.curso = form.cleaned_data['curso']
            perfil.ano_ingresso = form.cleaned_data['ano_ingresso']
            perfil.ano_formatura = form.cleaned_data['ano_formatura']
            perfil.whatsapp = form.cleaned_data.get('whatsapp', '')

            # Upload de documentos dinâmicos
            tipos_doc = TipoDocumento.objects.filter(ativo=True, obrigatorio=True)
            tipos_exigidos = [t for t in tipos_doc if perfil._documento_exigido(t)]
            doc_errors = []

            for tipo in tipos_exigidos:
                file_key = f'doc_{tipo.pk}'
                uploaded_files = request.FILES.getlist(file_key)

                if uploaded_files:
                    # Validar formato de todos os arquivos deste tipo
                    tipo_has_error = False
                    for uploaded_file in uploaded_files:
                        try:
                            validate_upload_dynamic(uploaded_file, tipo)
                        except Exception as e:
                            doc_errors.append(f'{tipo.nome}: {e}')
                            tipo_has_error = True
                            break

                    if tipo_has_error:
                        continue

                    # Deletar arquivos antigos do mesmo tipo para substituição completa
                    DocumentoAluno.objects.filter(perfil=perfil, tipo_documento=tipo).delete()

                    # Salvar todos os arquivos enviados (ex: frente e verso do RG)
                    for idx, uploaded_file in enumerate(uploaded_files):
                        filename = save_upload(uploaded_file)
                        DocumentoAluno.objects.create(
                            perfil=perfil,
                            tipo_documento=tipo,
                            arquivo_url=filename
                        )
                        # Compatibilidade legado com o primeiro arquivo
                        if idx == 0:
                            if tipo.nome == 'Identidade (RG)':
                                perfil.rg_url = filename
                            elif tipo.nome == 'Comprovante de Matrícula':
                                perfil.matricula_url = filename

                elif not is_resubmit:
                    # Se não é reenvio e não tem documento anterior, erro
                    if not DocumentoAluno.objects.filter(perfil=perfil, tipo_documento=tipo).exists():
                        doc_errors.append(f'{tipo.nome}: arquivo obrigatório.')

            if doc_errors:
                user_docs = list(DocumentoAluno.objects.filter(perfil=perfil))
                docs_existentes = {da.tipo_documento_id: da for da in user_docs}
                docs_count = {}
                for da in user_docs:
                    docs_count[da.tipo_documento_id] = docs_count.get(da.tipo_documento_id, 0) + 1
                tipos_exigidos_data = [{'tipo': t, 'tem_doc': docs_count.get(t.pk, 0) > 0, 'doc_count': docs_count.get(t.pk, 0)} for t in tipos_exigidos]
                return render(request, 'accounts/onboarding.html', {
                    'form': form, 'perfil': perfil, 'is_resubmit': is_resubmit,
                    'tipos_exigidos': tipos_exigidos, 'tipos_exigidos_data': tipos_exigidos_data,
                    'docs_existentes': docs_existentes, 'docs_count': docs_count,
                    'doc_errors': doc_errors, 'show_navbar': False,
                })

            # Atualiza status
            perfil.status_analise = 'pendente'
            perfil.motivo_rejeicao = ''
            perfil.save()

            return redirect('/conta/aguardando-analise/')

        # Form inválido
        from core.models import TipoDocumento as TD
        tipos_doc = TD.objects.filter(ativo=True, obrigatorio=True)
        tipos_exigidos = [t for t in tipos_doc if perfil._documento_exigido(t)]
        from .models import DocumentoAluno as DA
        user_docs = list(DA.objects.filter(perfil=perfil))
        docs_existentes = {da.tipo_documento_id: da for da in user_docs}
        docs_count = {}
        for da in user_docs:
            docs_count[da.tipo_documento_id] = docs_count.get(da.tipo_documento_id, 0) + 1
        tipos_exigidos_data = [{'tipo': t, 'tem_doc': docs_count.get(t.pk, 0) > 0, 'doc_count': docs_count.get(t.pk, 0)} for t in tipos_exigidos]
        return render(request, 'accounts/onboarding.html', {
            'form': form, 'perfil': perfil, 'is_resubmit': is_resubmit,
            'tipos_exigidos': tipos_exigidos, 'tipos_exigidos_data': tipos_exigidos_data,
            'docs_existentes': docs_existentes, 'docs_count': docs_count,
            'show_navbar': False,
        })


class ProfileView(LoginRequiredMixin, View):
    """Visualização do perfil do aluno."""

    def get(self, request):
        from attendance.models import Falta
        from .models import DocumentoAluno
        perfil = request.user.perfil
        faltas_ativas = PunishmentEngine.get_faltas_ativas(perfil).count()
        punicao_ativa = PunishmentEngine.get_punicao_ativa(perfil)
        faltas_historico = Falta.objects.filter(perfil=perfil, removida=False).order_by('-created_at')[:20]
        documentos = DocumentoAluno.objects.filter(perfil=perfil).select_related('tipo_documento')

        return render(request, 'accounts/profile.html', {
            'perfil': perfil,
            'faltas_ativas': faltas_ativas,
            'faltas_historico': faltas_historico,
            'punicao_ativa': punicao_ativa,
            'documentos': documentos,
            'show_navbar': True,
            'active_tab': 'perfil',
        })


class ServeDocumentView(LoginRequiredMixin, View):
    """Serve documentos protegidos (RG, matrícula) com verificação de ownership."""

    # Mapeamento de extensão para Content-Type seguro
    MIME_MAP = {
        '.pdf': 'application/pdf',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.png': 'image/png',
    }

    def get(self, request, filename):
        import os
        from pathlib import Path
        from django.http import FileResponse, Http404, HttpResponseForbidden
        from django.conf import settings

        perfil = request.user.perfil

        # SECURITY: Reject any path traversal attempts (../, /, etc.)
        if '..' in filename or '/' in filename or '\\' in filename:
            security_logger.warning(
                'Path traversal tentativa: filename=%s user=%s ip=%s',
                filename, request.user.email, request.META.get('REMOTE_ADDR', '')
            )
            raise Http404

        # SECURITY: Validate filename is a simple basename (no directory components)
        if filename != os.path.basename(filename):
            raise Http404

        # SECURITY: Validate filename matches UUID pattern (32 hex chars + extension)
        import re
        if not re.match(r'^[a-f0-9]{32}\.(jpg|jpeg|png|pdf)$', filename):
            raise Http404

        # Verifica ownership ou admin
        from .models import DocumentoAluno
        is_owner = (
            perfil.rg_url == filename or
            perfil.matricula_url == filename or
            DocumentoAluno.objects.filter(perfil=perfil, arquivo_url=filename).exists()
        )
        is_admin = perfil.role == 'admin'

        if not is_owner and not is_admin:
            return HttpResponseForbidden()

        # Log admin access to other users' documents
        if is_admin and not is_owner:
            from admin_panel.models import AuditLog
            # Encontrar o dono do documento
            target_perfil = Perfil.objects.filter(
                models.Q(rg_url=filename) | models.Q(matricula_url=filename)
            ).first()
            if not target_perfil:
                doc = DocumentoAluno.objects.filter(arquivo_url=filename).first()
                target_perfil = doc.perfil if doc else None
            AuditLog.objects.create(
                executor=perfil,
                acao=AuditLog.Acao.DOCUMENTO_ACESSADO,
                descricao=f'Admin acessou documento: {filename}',
                alvo_perfil=target_perfil,
            )

        filepath = Path(settings.UPLOAD_DIR) / filename

        # SECURITY: Resolve and verify the path is within UPLOAD_DIR
        try:
            filepath = filepath.resolve(strict=True)
        except (OSError, ValueError):
            raise Http404

        upload_dir = Path(settings.UPLOAD_DIR).resolve()
        if not str(filepath).startswith(str(upload_dir)):
            raise Http404

        # Determinar Content-Type seguro baseado na extensão
        ext = os.path.splitext(filename)[1].lower()
        content_type = self.MIME_MAP.get(ext, 'application/octet-stream')

        response = FileResponse(open(filepath, 'rb'), content_type=content_type)
        # Servir inline para visualização no browser (imagens e PDFs)
        response['Content-Disposition'] = f'inline; filename="{filename}"'
        response['X-Content-Type-Options'] = 'nosniff'
        # Permitir exibição em iframe do próprio site
        response['X-Frame-Options'] = 'SAMEORIGIN'
        # Remover CSP que o middleware vai adicionar (frame-ancestors 'none' bloqueia iframe)
        response._skip_csp = True
        return response


class ProfileEditView(LoginRequiredMixin, View):
    """Edição de dados acadêmicos via HTMX (não altera status_analise)."""

    def get(self, request):
        perfil = request.user.perfil
        if perfil.status_analise != 'aprovado':
            from django.http import HttpResponseForbidden
            return HttpResponseForbidden()

        form = ProfileEditForm(initial={
            'instituicao': perfil.instituicao,
            'curso': perfil.curso,
            'ano_ingresso': perfil.ano_ingresso,
            'ano_formatura': perfil.ano_formatura,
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
            perfil.ano_ingresso = form.cleaned_data['ano_ingresso']
            perfil.ano_formatura = form.cleaned_data['ano_formatura']
            perfil.save(update_fields=['instituicao', 'curso', 'ano_ingresso', 'ano_formatura', 'updated_at'])

            return render(request, 'accounts/partials/profile_academic_section.html', {
                'perfil': perfil,
            })

        return render(request, 'accounts/partials/profile_edit_form.html', {
            'form': form,
        })


class DocumentReuploadView(LoginRequiredMixin, View):
    """Permite ao aluno aprovado reenviar um documento. Não bloqueia imediatamente."""

    @transaction.atomic
    def post(self, request, doc_id):
        from .models import DocumentoAluno
        from .services import save_upload
        from .validators import validate_upload_dynamic

        perfil = request.user.perfil
        if perfil.status_analise not in ('aprovado', 'aprovado_prov', 'pendente') and perfil.role != 'admin':
            return HttpResponseForbidden('Apenas alunos aprovados podem reenviar documentos.')

        doc = DocumentoAluno.objects.filter(pk=doc_id, perfil=perfil).first()
        if not doc:
            from django.http import Http404
            raise Http404

        uploaded_file = request.FILES.get('arquivo')
        if not uploaded_file:
            messages.error(request, 'Nenhum arquivo enviado.')
            return redirect('profile')

        # Validar formato
        try:
            validate_upload_dynamic(uploaded_file, doc.tipo_documento)
        except Exception as e:
            messages.error(request, f'Arquivo inválido: {e}')
            return redirect('profile')

        # Salvar novo arquivo
        filename = save_upload(uploaded_file)
        doc.arquivo_url = filename
        doc.save(update_fields=['arquivo_url'])

        # Atualizar campos legado se aplicável
        if doc.tipo_documento.nome == 'Identidade (RG)':
            perfil.rg_url = filename
        elif doc.tipo_documento.nome == 'Comprovante de Matrícula':
            perfil.matricula_url = filename

        perfil.save(update_fields=['rg_url', 'matricula_url', 'updated_at'])
        messages.success(request, f'Documento "{doc.tipo_documento.nome}" atualizado.')

        # Activity log
        from admin_panel.activity import log_activity
        log_activity('admin_action', f'{perfil.nome_completo} reenviou documento: {doc.tipo_documento.nome}', perfil=perfil)

        return redirect('profile')


class SubmitDocsForReviewView(LoginRequiredMixin, View):
    """Aluno substitui documentos e envia para reanálise num único submit."""

    @transaction.atomic
    def post(self, request):
        from .models import DocumentoAluno
        from .services import save_upload
        from .validators import validate_upload_dynamic

        perfil = request.user.perfil

        # Processar arquivos enviados
        documentos = DocumentoAluno.objects.filter(perfil=perfil).select_related('tipo_documento')
        has_new_files = False

        for doc in documentos:
            file_key = f'doc_{doc.pk}'
            uploaded_file = request.FILES.get(file_key)
            if uploaded_file:
                # Validar formato
                try:
                    validate_upload_dynamic(uploaded_file, doc.tipo_documento)
                except Exception as e:
                    messages.error(request, f'{doc.tipo_documento.nome}: {e}')
                    return redirect('profile')

                # Salvar novo arquivo
                filename = save_upload(uploaded_file)
                doc.arquivo_url = filename
                doc.save(update_fields=['arquivo_url'])

                # Atualizar campos legado
                if doc.tipo_documento.nome == 'Identidade (RG)':
                    perfil.rg_url = filename
                elif doc.tipo_documento.nome == 'Comprovante de Matrícula':
                    perfil.matricula_url = filename

                has_new_files = True

        if not has_new_files:
            messages.error(request, 'Selecione pelo menos um documento para substituir.')
            return redirect('profile')

        # Admin não precisa voltar para análise
        if perfil.role == 'admin':
            perfil.save(update_fields=['rg_url', 'matricula_url', 'updated_at'])
            messages.success(request, 'Documentos atualizados.')
        else:
            perfil.status_analise = 'pendente'
            perfil.motivo_rejeicao = ''
            perfil.save(update_fields=['status_analise', 'motivo_rejeicao', 'rg_url', 'matricula_url', 'updated_at'])
            messages.success(request, 'Documentos enviados para análise.')

        # Activity log
        from admin_panel.activity import log_activity
        log_activity('admin_action', f'{perfil.nome_completo} reenviou documentos para análise.', perfil=perfil)

        if perfil.role == 'admin':
            return redirect('profile')
        return redirect('awaiting_review')


class SavePushSubscriptionView(LoginRequiredMixin, View):
    """Salva a push subscription do navegador no perfil do usuário."""

    MAX_BODY_SIZE = 4096  # 4KB — subscription payloads são ~500 bytes
    MAX_ENDPOINT_LENGTH = 2048
    MAX_KEY_LENGTH = 512

    def post(self, request):
        if len(request.body) > self.MAX_BODY_SIZE:
            return JsonResponse({"ok": False, "error": "payload too large"}, status=413)

        try:
            data = json.loads(request.body)

            # Validar que é um dict e não tem campos extras inesperados
            allowed_keys = {'endpoint', 'keys', 'expirationTime'}
            if not isinstance(data, dict) or not (set(data.keys()) <= allowed_keys):
                return JsonResponse({"ok": False, "error": "invalid schema"}, status=400)

            # Validar endpoint
            endpoint = data.get("endpoint")
            if not isinstance(endpoint, str) or not endpoint.startswith("https://"):
                return JsonResponse({"ok": False, "error": "invalid endpoint"}, status=400)
            if len(endpoint) > self.MAX_ENDPOINT_LENGTH:
                return JsonResponse({"ok": False, "error": "endpoint too long"}, status=400)

            # Validar keys
            keys = data.get("keys")
            if not isinstance(keys, dict):
                return JsonResponse({"ok": False, "error": "invalid keys"}, status=400)

            # Keys deve conter exatamente p256dh e auth
            allowed_key_fields = {'p256dh', 'auth'}
            if set(keys.keys()) != allowed_key_fields:
                return JsonResponse({"ok": False, "error": "invalid keys schema"}, status=400)

            p256dh = keys.get("p256dh", "")
            auth = keys.get("auth", "")

            if not isinstance(p256dh, str) or not p256dh or len(p256dh) > self.MAX_KEY_LENGTH:
                return JsonResponse({"ok": False, "error": "invalid p256dh"}, status=400)
            if not isinstance(auth, str) or not auth or len(auth) > self.MAX_KEY_LENGTH:
                return JsonResponse({"ok": False, "error": "invalid auth"}, status=400)

            # Validar expirationTime se presente
            if 'expirationTime' in data and data['expirationTime'] is not None:
                if not isinstance(data['expirationTime'], (int, float)):
                    return JsonResponse({"ok": False, "error": "invalid expirationTime"}, status=400)

            # Salvar apenas os campos validados (não o payload raw)
            clean_subscription = {
                "endpoint": endpoint,
                "keys": {"p256dh": p256dh, "auth": auth},
            }
            if 'expirationTime' in data:
                clean_subscription["expirationTime"] = data["expirationTime"]

            perfil = request.user.perfil
            perfil.push_subscription = clean_subscription
            perfil.save(update_fields=["push_subscription", "updated_at"])
            return JsonResponse({"ok": True})
        except (json.JSONDecodeError, Exception):
            return JsonResponse({"ok": False}, status=400)


class HistoricoViagensView(LoginRequiredMixin, View):
    """Histórico de viagens realizadas pelo aluno."""

    def get(self, request):
        from attendance.models import Chamada
        from itertools import groupby

        perfil = request.user.perfil
        viagens = (
            Chamada.objects.filter(perfil=perfil, presente=True, consolidada=True)
            .order_by('-consolidada_em', '-timestamp')[:50]
        )

        # Agrupar por (ano, semana) para evitar misturar semanas de anos diferentes
        semanas = []
        for key, items in groupby(viagens, key=lambda c: (
            c.consolidada_em.isocalendar()[0] if c.consolidada_em else c.timestamp.isocalendar()[0],
            c.consolidada_em.isocalendar()[1] if c.consolidada_em else c.timestamp.isocalendar()[1],
        )):
            semanas.append(list(items))

        return render(request, 'accounts/historico.html', {
            'semanas': semanas,
            'total_viagens': viagens.count(),
            'perfil': perfil,
            'show_navbar': True,
            'active_tab': 'perfil',
        })


class ConquistasView(LoginRequiredMixin, View):
    """Tela de conquistas do aluno."""

    def get(self, request):
        from .models import Conquista, ConquistaAluno
        perfil = request.user.perfil
        todas = Conquista.objects.all()
        obtidas_ids = set(
            ConquistaAluno.objects.filter(perfil=perfil).values_list('conquista_id', flat=True)
        )
        conquistas = []
        for c in todas:
            conquistas.append({
                'conquista': c,
                'obtida': c.id in obtidas_ids,
            })
        return render(request, 'accounts/conquistas.html', {
            'conquistas': conquistas,
            'total_obtidas': len(obtidas_ids),
            'total': todas.count(),
            'perfil': perfil,
            'show_navbar': True,
            'active_tab': 'perfil',
        })


class AwaitingReviewView(LoginRequiredMixin, View):
    """Tela de aguardando análise do cadastro."""

    def get(self, request):
        return render(request, 'accounts/awaiting_review_placeholder.html', {'show_navbar': False})


class RejectedView(LoginRequiredMixin, View):
    """Tela de cadastro reprovado com dados reais do perfil."""

    def get(self, request):
        return render(request, 'accounts/rejected.html', {
            'perfil': request.user.perfil,
            'show_navbar': False,
        })


class ConfirmPasswordView(LoginRequiredMixin, View):
    """
    Re-autenticação para ações destrutivas.
    GET: exibe formulário de confirmação de senha.
    POST: valida senha e atualiza _auth_time na sessão.
    """

    def get(self, request):
        return render(request, 'accounts/confirm_password.html', {'show_navbar': False})

    def post(self, request):
        import time as _time
        password = request.POST.get('password', '')
        if request.user.check_password(password):
            request.session['_auth_time'] = int(_time.time())
            next_url = request.session.pop('_reauth_next', '/')
            return redirect(next_url)
        return render(request, 'accounts/confirm_password.html', {
            'error': 'Senha incorreta.',
            'show_navbar': False,
        })


class RequestAccountDeletionView(LoginRequiredMixin, View):
    """Solicita exclusão da conta (desativa + agenda remoção em 30 dias)."""

    def get(self, request):
        perfil = request.user.perfil
        return render(request, 'accounts/delete_account.html', {
            'perfil': perfil,
            'show_navbar': False,
        })

    def post(self, request):
        from django.utils import timezone
        perfil = request.user.perfil
        motivo = request.POST.get('motivo', '').strip()[:300]
        senha = request.POST.get('password', '')

        if not request.user.check_password(senha):
            return render(request, 'accounts/delete_account.html', {
                'perfil': perfil,
                'error': 'Senha incorreta.',
                'show_navbar': False,
            })

        perfil.exclusao_solicitada_em = timezone.now()
        perfil.exclusao_motivo = motivo
        perfil.save(update_fields=['exclusao_solicitada_em', 'exclusao_motivo', 'updated_at'])

        # Desativar conta
        request.user.is_active = False
        request.user.save(update_fields=['is_active'])

        # Activity log
        from admin_panel.activity import log_activity
        log_activity('admin_action', f'{perfil.nome_completo} solicitou exclusão de conta. Motivo: {motivo}', perfil=perfil)

        # Logout
        from django.contrib.auth import logout
        logout(request)

        return redirect('login')


class CancelAccountDeletionView(LoginRequiredMixin, View):
    """Cancela solicitação de exclusão e reativa a conta."""

    def post(self, request):
        perfil = request.user.perfil
        if perfil.exclusao_solicitada_em:
            perfil.exclusao_solicitada_em = None
            perfil.exclusao_motivo = ''
            perfil.save(update_fields=['exclusao_solicitada_em', 'exclusao_motivo', 'updated_at'])

            from admin_panel.activity import log_activity
            log_activity('admin_action', f'{perfil.nome_completo} cancelou a exclusão de conta.', perfil=perfil)

        return redirect('profile')


class EmailVerificationSentView(View):
    """Tela informando que o e-mail de verificação foi enviado."""

    def get(self, request):
        return render(request, 'accounts/email_verification_sent.html', {'show_navbar': False})


class VerifyEmailView(View):
    """Verifica token de e-mail e ativa a conta."""

    def get(self, request, token):
        from .models import EmailVerificationToken

        try:
            import uuid
            uuid.UUID(str(token))  # Validate UUID format
        except (ValueError, AttributeError):
            return render(request, 'accounts/email_verification_invalid.html', {'show_navbar': False})

        verification = EmailVerificationToken.objects.filter(token=token).first()

        if not verification or not verification.is_valid:
            return render(request, 'accounts/email_verification_invalid.html', {'show_navbar': False})

        # Ativar conta e marcar token como usado
        user = verification.user
        user.is_active = True
        user.save(update_fields=['is_active'])
        verification.used = True
        verification.save(update_fields=['used'])

        # Logar o usuário
        login(request, user)
        request.session['_auth_time'] = int(__import__('time').time())

        return redirect('/')
