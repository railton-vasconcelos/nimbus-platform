from django import forms
from core.models import ConfiguracaoOnibus


DARK_INPUT_CLASS = (
    'w-full bg-zinc-700 border border-zinc-600 text-zinc-100 '
    'rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-emerald-500'
)

TIME_FORMATS = ['%H:%M', '%H:%M:%S']


class ConfigForm(forms.ModelForm):
    """Formulário de configuração do ônibus e janela de inscrição."""

    DIA_CHOICES = [
        (1, 'Segunda'),
        (2, 'Terça'),
        (3, 'Quarta'),
        (4, 'Quinta'),
        (5, 'Sexta'),
        (6, 'Sábado'),
        (7, 'Domingo'),
    ]

    capacidade = forms.IntegerField(
        min_value=1,
        label='Capacidade do ônibus',
        widget=forms.NumberInput(attrs={'class': DARK_INPUT_CLASS, 'min': '1'}),
    )

    limite_faltas = forms.IntegerField(
        min_value=1,
        initial=3,
        required=False,
        label='Limite de faltas para suspensão',
        help_text='Quantidade de faltas acumuladas que gera suspensão no ciclo seguinte (Ida e Volta).',
        widget=forms.NumberInput(attrs={'class': DARK_INPUT_CLASS, 'min': '1'}),
    )

    def clean_limite_faltas(self):
        val = self.cleaned_data.get('limite_faltas')
        if not val or val < 1:
            return 3
        return val

    dia_viagem_ida = forms.TypedChoiceField(
        coerce=int,
        choices=DIA_CHOICES,
        label='Dia da viagem IDA',
        widget=forms.Select(attrs={'class': DARK_INPUT_CLASS}),
    )

    horario_ida = forms.TimeField(
        label='Horário de partida IDA',
        input_formats=TIME_FORMATS,
        widget=forms.TimeInput(attrs={'type': 'time', 'class': DARK_INPUT_CLASS}),
    )

    dia_viagem_volta = forms.TypedChoiceField(
        coerce=int,
        choices=DIA_CHOICES,
        label='Dia da viagem VOLTA',
        widget=forms.Select(attrs={'class': DARK_INPUT_CLASS}),
    )

    horario_volta = forms.TimeField(
        label='Horário de partida VOLTA',
        input_formats=TIME_FORMATS,
        widget=forms.TimeInput(attrs={'type': 'time', 'class': DARK_INPUT_CLASS}),
    )

    dia_abertura = forms.TypedChoiceField(
        coerce=int,
        choices=DIA_CHOICES,
        label='Dia de abertura do formulário',
        widget=forms.Select(attrs={'class': DARK_INPUT_CLASS}),
    )

    hora_abertura = forms.TimeField(
        label='Hora de abertura',
        input_formats=TIME_FORMATS,
        widget=forms.TimeInput(attrs={'type': 'time', 'class': DARK_INPUT_CLASS}),
    )

    dia_fechamento = forms.TypedChoiceField(
        coerce=int,
        choices=DIA_CHOICES,
        label='Dia de fechamento do formulário',
        widget=forms.Select(attrs={'class': DARK_INPUT_CLASS}),
    )

    hora_fechamento = forms.TimeField(
        label='Hora de fechamento',
        input_formats=TIME_FORMATS,
        widget=forms.TimeInput(attrs={'type': 'time', 'class': DARK_INPUT_CLASS}),
    )

    minutos_fechar_antes_ida = forms.IntegerField(
        min_value=0,
        label='Fechar gerenciamento (min antes da IDA)',
        widget=forms.NumberInput(attrs={'class': DARK_INPUT_CLASS, 'min': '0'}),
    )

    minutos_reabrir_apos_ida = forms.IntegerField(
        min_value=0,
        label='Reabrir gerenciamento (min após a IDA)',
        widget=forms.NumberInput(attrs={'class': DARK_INPUT_CLASS, 'min': '0'}),
    )

    minutos_fechar_antes_volta = forms.IntegerField(
        min_value=0,
        label='Fechar gerenciamento (min antes da VOLTA)',
        widget=forms.NumberInput(attrs={'class': DARK_INPUT_CLASS, 'min': '0'}),
    )

    minutos_reabrir_apos_volta = forms.IntegerField(
        min_value=0,
        label='Reabrir gerenciamento (min após a VOLTA)',
        widget=forms.NumberInput(attrs={'class': DARK_INPUT_CLASS, 'min': '0'}),
    )

    reset_mode = forms.ChoiceField(
        choices=ConfiguracaoOnibus.RESET_MODE_CHOICES,
        label='Modo de reset da lista',
        widget=forms.Select(attrs={'class': DARK_INPUT_CLASS}),
    )

    reset_minutos_antes_abertura = forms.IntegerField(
        min_value=0,
        required=False,
        label='Reset X minutos antes da abertura',
        widget=forms.NumberInput(attrs={'class': DARK_INPUT_CLASS, 'min': '0'}),
    )

    reset_dia = forms.TypedChoiceField(
        coerce=int,
        required=False,
        choices=[(0, '—')] + DIA_CHOICES,
        label='Dia do reset (modo horário fixo)',
        widget=forms.Select(attrs={'class': DARK_INPUT_CLASS}),
    )

    reset_hora = forms.TimeField(
        required=False,
        label='Hora do reset (modo horário fixo)',
        input_formats=TIME_FORMATS,
        widget=forms.TimeInput(attrs={'type': 'time', 'class': DARK_INPUT_CLASS}),
    )

    logo = forms.ImageField(
        required=False,
        label='Logo do sistema',
        widget=forms.ClearableFileInput(attrs={'class': DARK_INPUT_CLASS, 'accept': 'image/png,image/jpeg'}),
    )

    favicon = forms.ImageField(
        required=False,
        label='Favicon (ícone da aba)',
        widget=forms.ClearableFileInput(attrs={'class': DARK_INPUT_CLASS, 'accept': 'image/png,image/jpeg'}),
    )

    logo_municipio = forms.ImageField(
        required=False,
        label='Logo do município (listas)',
        help_text='Brasão/logo que aparece nas listas de passageiros exportadas.',
        widget=forms.ClearableFileInput(attrs={'class': DARK_INPUT_CLASS, 'accept': 'image/png,image/jpeg'}),
    )

    senha_motorista = forms.CharField(
        required=False,
        label='Senha do painel do motorista',
        help_text='Deixe vazio para desativar o acesso do motorista.',
        widget=forms.PasswordInput(attrs={
            'class': DARK_INPUT_CLASS,
            'placeholder': 'Digite uma nova senha',
            'autocomplete': 'new-password',
        }),
    )

    class Meta:
        model = ConfiguracaoOnibus
        fields = [
            'capacidade',
            'dia_viagem_ida',
            'horario_ida',
            'dia_viagem_volta',
            'horario_volta',
            'dia_abertura',
            'hora_abertura',
            'dia_fechamento',
            'hora_fechamento',
            'minutos_fechar_antes_ida',
            'minutos_reabrir_apos_ida',
            'minutos_fechar_antes_volta',
            'minutos_reabrir_apos_volta',
            'reset_mode',
            'reset_minutos_antes_abertura',
            'reset_dia',
            'reset_hora',
            'logo',
            'favicon',
            'logo_municipio',
            'senha_motorista',
            'limite_faltas',
        ]

    def _validate_image(self, file):
        if not file:
            return file
        # Se não é um upload novo (é o valor existente do banco), não validar
        if not hasattr(file, 'content_type'):
            return file
        max_size = 2 * 1024 * 1024  # 2MB
        if file.size > max_size:
            raise forms.ValidationError('Imagem excede o tamanho máximo de 2MB.')
        allowed_types = {'image/png', 'image/jpeg'}
        content_type = getattr(file, 'content_type', '')
        if content_type not in allowed_types:
            raise forms.ValidationError('Formato não permitido. Use PNG ou JPG.')
        return file

    def clean_logo(self):
        return self._validate_image(self.cleaned_data.get('logo'))

    def clean_favicon(self):
        return self._validate_image(self.cleaned_data.get('favicon'))

    def clean_logo_municipio(self):
        return self._validate_image(self.cleaned_data.get('logo_municipio'))

    def clean_capacidade(self):
        capacidade = self.cleaned_data.get('capacidade')
        if capacidade is not None and capacidade < 1:
            raise forms.ValidationError('A capacidade deve ser no mínimo 1.')
        return capacidade

    def clean_dia_abertura(self):
        dia = self.cleaned_data.get('dia_abertura')
        if dia not in range(1, 8):
            raise forms.ValidationError('Dia deve estar entre 1 e 7.')
        return dia

    def clean_dia_fechamento(self):
        dia = self.cleaned_data.get('dia_fechamento')
        if dia not in range(1, 8):
            raise forms.ValidationError('Dia deve estar entre 1 e 7.')
        return dia

    def clean_reset_dia(self):
        dia = self.cleaned_data.get('reset_dia')
        if dia == 0:
            return None
        return dia

    def clean_senha_motorista(self):
        senha = self.cleaned_data.get('senha_motorista', '').strip()
        desativar = self.data.get('desativar_senha_motorista') == 'on'
        if desativar:
            return ''
        if not senha and self.instance and self.instance.pk and self.instance.senha_motorista:
            return self.instance.senha_motorista
        return senha
