from django import forms
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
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
        min_length=8,
        max_length=128,
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Mínimo 8 caracteres',
            'autocomplete': 'new-password',
            'class': 'w-full rounded-full px-6 py-4 text-base outline-none transition-colors border-2 pr-12',
            'style': 'font-family: Inter, sans-serif; background-color: #14181B; color: #FFFFFF; border-color: #262D34;',
            'onfocus': "this.style.borderColor='#4B39EF'",
            'onblur': "this.style.borderColor='#262D34'",
        })
    )
    password_confirm = forms.CharField(
        min_length=8,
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

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('Este e-mail já está em uso.')
        return email

    def clean(self):
        cleaned_data = super().clean()
        pw = cleaned_data.get('password')
        pw_confirm = cleaned_data.get('password_confirm')
        if pw and pw_confirm and pw != pw_confirm:
            self.add_error('password_confirm', 'As senhas não coincidem.')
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
            user = authenticate(username=email, password=password)
            if user is None:
                raise forms.ValidationError('E-mail ou senha incorretos.')
            cleaned_data['user'] = user
        return cleaned_data


class ProfileForm(forms.Form):
    """Formulário de completar perfil (onboarding)."""

    nome_completo = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'placeholder': 'Digite como está no documento.',
            'class': INPUT_CLASS,
            'style': INPUT_STYLE,
            'onfocus': "this.style.borderColor='#10B981'",
            'onblur': "this.style.borderColor='#3F3F46'",
        })
    )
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

    def clean_ano_ingresso(self):
        value = self.cleaned_data['ano_ingresso']
        # Extrai apenas os 4 primeiros dígitos
        digits = re.sub(r'[^0-9]', '', value)[:4]
        if len(digits) != 4:
            raise forms.ValidationError('Ano de ingresso inválido.')
        year = int(digits)
        if year < 1990 or year > date.today().year:
            raise forms.ValidationError(f'Ano deve estar entre 1990 e {date.today().year}.')
        return year

    def clean_ano_formatura(self):
        value = self.cleaned_data['ano_formatura']
        digits = re.sub(r'[^0-9]', '', value)[:4]
        if len(digits) != 4:
            raise forms.ValidationError('Ano de formatura inválido.')
        year = int(digits)
        if year < 1990 or year > date.today().year + 10:
            raise forms.ValidationError(f'Ano deve estar entre 1990 e {date.today().year + 10}.')
        return year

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


class ProfileEditForm(forms.Form):
    """Formulário para edição de instituição e curso (aluno aprovado)."""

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
