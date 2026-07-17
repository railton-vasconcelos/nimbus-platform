from django import forms
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from datetime import date
import re
from .validators import validate_cpf, validate_upload


# Classes CSS reutilizáveis para inputs no tema FlutterFlow
INPUT_CLASS = 'w-full rounded-xl px-4 py-3.5 text-sm outline-none transition-colors border'
INPUT_STYLE = 'font-family: Inter, sans-serif; background-color: #27272A; color: #FFFFFF; border-color: #3F3F46;'


class RegisterForm(forms.Form):
    """Formulário de registro com e-mail como username."""

    email = forms.EmailField(
        max_length=254,
        widget=forms.EmailInput(attrs={
            'placeholder': 'seu@email.com',
            'autocomplete': 'email',
            'class': 'w-full rounded-full px-6 py-4 text-base outline-none transition-colors border-2',
            'style': 'font-family: Inter, sans-serif; background-color: #14181B; color: #FFFFFF; border-color: #1D2428;',
            'onfocus': "this.style.borderColor='#4B39EF'",
            'onblur': "this.style.borderColor='#1D2428'",
        })
    )
    password = forms.CharField(
        min_length=6,
        max_length=128,
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Mínimo 6 caracteres',
            'autocomplete': 'new-password',
            'class': 'w-full rounded-full px-6 py-4 text-base outline-none transition-colors border-2 pr-12',
            'style': 'font-family: Inter, sans-serif; background-color: #14181B; color: #FFFFFF; border-color: #262D34;',
            'onfocus': "this.style.borderColor='#4B39EF'",
            'onblur': "this.style.borderColor='#262D34'",
        })
    )
    password_confirm = forms.CharField(
        min_length=6,
        max_length=128,
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Confirme sua senha',
            'autocomplete': 'new-password',
            'class': 'w-full rounded-full px-6 py-4 text-base outline-none transition-colors border-2 pr-12',
            'style': 'font-family: Inter, sans-serif; background-color: #14181B; color: #FFFFFF; border-color: #262D34;',
            'onfocus': "this.style.borderColor='#4B39EF'",
            'onblur': "this.style.borderColor='#262D34'",
        })
    )
    aceite_termos = forms.BooleanField(
        required=True,
        error_messages={'required': 'Você precisa aceitar os termos de uso para se cadastrar.'},
    )

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        # Não revelamos se o e-mail já existe — tratado na view
        return email

    def clean(self):
        cleaned_data = super().clean()
        pw = cleaned_data.get('password')
        pw_confirm = cleaned_data.get('password_confirm')
        if pw and pw_confirm and pw != pw_confirm:
            self.add_error('password_confirm', 'As senhas não coincidem.')
        # Roda AUTH_PASSWORD_VALIDATORS (sequencial, comum, numérica, etc.)
        if pw:
            try:
                validate_password(pw)
            except forms.ValidationError as e:
                self.add_error('password', e)
        return cleaned_data


class LoginForm(forms.Form):
    """Formulário de login."""

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'placeholder': 'Email',
            'autocomplete': 'email',
            'class': 'w-full rounded-full px-6 py-4 text-base outline-none transition-colors border-2',
            'style': 'font-family: Inter, sans-serif; background-color: #14181B; color: #FFFFFF; border-color: #1D2428;',
            'onfocus': "this.style.borderColor='#4B39EF'",
            'onblur': "this.style.borderColor='#1D2428'",
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Senha',
            'autocomplete': 'current-password',
            'class': 'w-full rounded-full px-6 py-4 text-base outline-none transition-colors border-2 pr-12',
            'style': 'font-family: Inter, sans-serif; background-color: #14181B; color: #FFFFFF; border-color: #262D34;',
            'onfocus': "this.style.borderColor='#4B39EF'",
            'onblur': "this.style.borderColor='#262D34'",
        })
    )

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get('email', '').lower()
        password = cleaned_data.get('password')

        if email and password:
            # First try normal auth
            user = authenticate(username=email, password=password)
            if user is None:
                # Check if it's a deactivated account pending deletion
                from django.contrib.auth.models import User
                try:
                    inactive_user = User.objects.get(username=email, is_active=False)
                    if inactive_user.check_password(password):
                        perfil = getattr(inactive_user, 'perfil', None)
                        if perfil and perfil.exclusao_solicitada_em:
                            # Reactivate account
                            inactive_user.is_active = True
                            inactive_user.save(update_fields=['is_active'])
                            user = inactive_user
                        else:
                            raise forms.ValidationError('E-mail ou senha incorretos.')
                    else:
                        raise forms.ValidationError('E-mail ou senha incorretos.')
                except User.DoesNotExist:
                    raise forms.ValidationError('E-mail ou senha incorretos.')
            cleaned_data['user'] = user
        return cleaned_data


class ProfileForm(forms.Form):
    """Formulário de completar perfil (onboarding)."""

    nome_completo = forms.CharField(
        max_length=150,
        label='Nome Civil',
        widget=forms.TextInput(attrs={
            'placeholder': 'Digite como está no documento.',
            'class': INPUT_CLASS,
            'style': INPUT_STYLE,
            'onfocus': "this.style.borderColor='#10B981'",
            'onblur': "this.style.borderColor='#3F3F46'",
        })
    )

    nome_social = forms.CharField(
        max_length=150,
        required=False,
        label='Nome Social (opcional)',
        widget=forms.TextInput(attrs={
            'placeholder': 'Como prefere ser chamado(a)',
            'class': INPUT_CLASS,
            'style': INPUT_STYLE,
            'onfocus': "this.style.borderColor='#10B981'",
            'onblur': "this.style.borderColor='#3F3F46'",
        })
    )

    def clean_nome_completo(self):
        from .services import format_person_name
        nome = self.cleaned_data['nome_completo']
        formatted = format_person_name(nome)
        if not formatted or len(formatted) < 3:
            raise forms.ValidationError('Nome deve ter pelo menos 3 caracteres.')
        if len(formatted.split()) < 2:
            raise forms.ValidationError('Informe o nome completo (nome e sobrenome).')
        return formatted

    def clean_nome_social(self):
        from .services import format_person_name
        nome = self.cleaned_data.get('nome_social', '').strip()
        if not nome:
            return ''
        formatted = format_person_name(nome)
        if len(formatted) < 2:
            raise forms.ValidationError('Nome social deve ter pelo menos 2 caracteres.')
        return formatted
    cpf = forms.CharField(
        max_length=14,  # com máscara: 000.000.000-00
        widget=forms.TextInput(attrs={
            'placeholder': '000.000.000-00',
            'class': INPUT_CLASS,
            'style': INPUT_STYLE,
            'onfocus': "this.style.borderColor='#10B981'",
            'onblur': "this.style.borderColor='#3F3F46'",
            'inputmode': 'numeric',
        })
    )
    instituicao = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'placeholder': 'Ex: UFC, UECE, IFCE...',
            'class': INPUT_CLASS,
            'style': INPUT_STYLE,
            'onfocus': "this.style.borderColor='#10B981'",
            'onblur': "this.style.borderColor='#3F3F46'",
        })
    )
    curso = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'placeholder': 'Ex: Ciência da Computação',
            'class': INPUT_CLASS,
            'style': INPUT_STYLE,
            'onfocus': "this.style.borderColor='#10B981'",
            'onblur': "this.style.borderColor='#3F3F46'",
        })
    )
    ano_ingresso = forms.CharField(
        max_length=6,
        widget=forms.TextInput(attrs={
            'placeholder': '2022.1',
            'class': INPUT_CLASS,
            'style': INPUT_STYLE,
            'onfocus': "this.style.borderColor='#10B981'",
            'onblur': "this.style.borderColor='#3F3F46'",
            'inputmode': 'numeric',
        })
    )
    ano_formatura = forms.CharField(
        max_length=6,
        widget=forms.TextInput(attrs={
            'placeholder': '2026.2',
            'class': INPUT_CLASS,
            'style': INPUT_STYLE,
            'onfocus': "this.style.borderColor='#10B981'",
            'onblur': "this.style.borderColor='#3F3F46'",
            'inputmode': 'numeric',
        })
    )
    whatsapp = forms.CharField(
        max_length=15,
        required=True,
        label='WhatsApp',
        widget=forms.TextInput(attrs={
            'placeholder': '(85) 99999-8888',
            'class': INPUT_CLASS,
            'style': INPUT_STYLE,
            'onfocus': "this.style.borderColor='#10B981'",
            'onblur': "this.style.borderColor='#3F3F46'",
            'inputmode': 'tel',
        })
    )
    rg_file = forms.FileField(
        required=True,
        widget=forms.ClearableFileInput(attrs={
            'accept': '.jpg,.jpeg,.png,.pdf',
            'class': 'hidden',
            'id': 'rg-input',
        })
    )
    matricula_file = forms.FileField(
        required=True,
        widget=forms.ClearableFileInput(attrs={
            'accept': '.jpg,.jpeg,.png,.pdf',
            'class': 'hidden',
            'id': 'matricula-input',
        })
    )

    def clean_cpf(self):
        cpf_raw = self.cleaned_data['cpf']
        return validate_cpf(cpf_raw)

    def clean_instituicao(self):
        from core.models import Instituicao
        value = self.cleaned_data['instituicao'].strip()
        if not value:
            raise forms.ValidationError('Selecione uma instituição.')
        if value == 'Não está na lista':
            return value
        if not Instituicao.objects.filter(nome=value, ativo=True).exists():
            raise forms.ValidationError('Instituição não encontrada. Selecione da lista.')
        return value

    def clean_curso(self):
        from core.models import Curso
        value = self.cleaned_data['curso'].strip()
        if not value:
            raise forms.ValidationError('Selecione um curso.')
        if value == 'Não está na lista':
            return value
        if not Curso.objects.filter(nome=value, ativo=True).exists():
            raise forms.ValidationError('Curso não encontrado. Selecione da lista.')
        return value

    def clean_ano_ingresso(self):
        value = self.cleaned_data['ano_ingresso'].strip()
        # Formato esperado: AAAA.S (ex: 2022.1)
        match = re.match(r'^(\d{4})\.[12]$', value)
        if not match:
            raise forms.ValidationError('Formato inválido. Use AAAA.S (ex: 2022.1)')
        year = int(match.group(1))
        if year < 1990 or year > date.today().year:
            raise forms.ValidationError(f'Ano deve estar entre 1990 e {date.today().year}.')
        return value

    def clean_ano_formatura(self):
        value = self.cleaned_data['ano_formatura'].strip()
        match = re.match(r'^(\d{4})\.[12]$', value)
        if not match:
            raise forms.ValidationError('Formato inválido. Use AAAA.S (ex: 2026.2)')
        year = int(match.group(1))
        if year < 1990 or year > date.today().year + 10:
            raise forms.ValidationError(f'Ano deve estar entre 1990 e {date.today().year + 10}.')
        return value

    def clean_whatsapp(self):
        value = self.cleaned_data.get('whatsapp', '').strip()
        if not value:
            raise forms.ValidationError('WhatsApp é obrigatório.')
        # Remove formatação
        digits = re.sub(r'[^0-9]', '', value)
        if len(digits) < 10 or len(digits) > 13:
            raise forms.ValidationError('Número inválido. Use DDD + número (10 ou 11 dígitos).')
        # Se tem 13 dígitos, deve começar com 55 (código do Brasil)
        if len(digits) == 13 and not digits.startswith('55'):
            raise forms.ValidationError('Número inválido. Para números internacionais, inclua o código do país.')
        # Normaliza: se tem 10-11 dígitos, é sem código do país
        if len(digits) <= 11:
            return digits
        # Se tem 12-13, mantém
        return digits

    def clean_rg_file(self):
        f = self.cleaned_data.get('rg_file')
        if f:
            validate_upload(f)
        return f

    def clean_matricula_file(self):
        f = self.cleaned_data.get('matricula_file')
        if f:
            validate_upload(f)
        return f

    def clean(self):
        cleaned_data = super().clean()
        ingresso = cleaned_data.get('ano_ingresso', '')
        formatura = cleaned_data.get('ano_formatura', '')
        if ingresso and formatura:
            # Compara como tupla (ano, semestre) — ex: "2025.1" > "2024.2"
            try:
                ing_parts = ingresso.split('.')
                form_parts = formatura.split('.')
                ing_tuple = (int(ing_parts[0]), int(ing_parts[1]))
                form_tuple = (int(form_parts[0]), int(form_parts[1]))
                if ing_tuple >= form_tuple:
                    self.add_error('ano_formatura', 'A data de formatura deve ser posterior à data de ingresso.')
            except (ValueError, IndexError):
                pass
        return cleaned_data


class ProfileEditForm(forms.Form):
    """Formulário para edição de dados acadêmicos (aluno aprovado)."""

    instituicao = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'placeholder': 'Ex: UFC, UECE, IFCE...',
            'class': INPUT_CLASS,
            'style': INPUT_STYLE,
            'onfocus': "this.style.borderColor='#10B981'",
            'onblur': "this.style.borderColor='#3F3F46'",
        })
    )
    curso = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'placeholder': 'Ex: Ciência da Computação',
            'class': INPUT_CLASS,
            'style': INPUT_STYLE,
            'onfocus': "this.style.borderColor='#10B981'",
            'onblur': "this.style.borderColor='#3F3F46'",
        })
    )
    ano_ingresso = forms.CharField(
        max_length=6,
        widget=forms.TextInput(attrs={
            'placeholder': '2022.1',
            'class': INPUT_CLASS,
            'style': INPUT_STYLE,
            'onfocus': "this.style.borderColor='#10B981'",
            'onblur': "this.style.borderColor='#3F3F46'",
            'inputmode': 'numeric',
        })
    )
    ano_formatura = forms.CharField(
        max_length=6,
        widget=forms.TextInput(attrs={
            'placeholder': '2026.2',
            'class': INPUT_CLASS,
            'style': INPUT_STYLE,
            'onfocus': "this.style.borderColor='#10B981'",
            'onblur': "this.style.borderColor='#3F3F46'",
            'inputmode': 'numeric',
        })
    )

    def clean_ano_ingresso(self):
        value = self.cleaned_data['ano_ingresso'].strip()
        match = re.match(r'^(\d{4})\.[12]$', value)
        if not match:
            raise forms.ValidationError('Formato inválido. Use AAAA.S (ex: 2022.1)')
        year = int(match.group(1))
        if year < 1990 or year > date.today().year:
            raise forms.ValidationError(f'Ano deve estar entre 1990 e {date.today().year}.')
        return value

    def clean_ano_formatura(self):
        value = self.cleaned_data['ano_formatura'].strip()
        match = re.match(r'^(\d{4})\.[12]$', value)
        if not match:
            raise forms.ValidationError('Formato inválido. Use AAAA.S (ex: 2026.2)')
        year = int(match.group(1))
        if year < 1990 or year > date.today().year + 10:
            raise forms.ValidationError(f'Ano deve estar entre 1990 e {date.today().year + 10}.')
        return value

    def clean(self):
        cleaned_data = super().clean()
        ingresso = cleaned_data.get('ano_ingresso', '')
        formatura = cleaned_data.get('ano_formatura', '')
        if ingresso and formatura:
            try:
                ing_parts = ingresso.split('.')
                form_parts = formatura.split('.')
                ing_tuple = (int(ing_parts[0]), int(ing_parts[1]))
                form_tuple = (int(form_parts[0]), int(form_parts[1]))
                if ing_tuple >= form_tuple:
                    self.add_error('ano_formatura', 'A data de formatura deve ser posterior à data de ingresso.')
            except (ValueError, IndexError):
                pass
        return cleaned_data
