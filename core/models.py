from django.db import models


class Instituicao(models.Model):
    """Instituição de ensino disponível para seleção no onboarding."""

    nome = models.CharField(max_length=200, unique=True)
    ativo = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Instituição'
        verbose_name_plural = 'Instituições'
        ordering = ['nome']

    def __str__(self):
        return self.nome


class Curso(models.Model):
    """Curso disponível para seleção (independente de instituição)."""

    nome = models.CharField(max_length=200, unique=True)
    ativo = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Curso'
        verbose_name_plural = 'Cursos'
        ordering = ['nome']

    def __str__(self):
        return self.nome


class ConfiguracaoOnibus(models.Model):
    """Singleton — configurações globais do ônibus e janela de inscrição."""

    capacidade = models.PositiveIntegerField(default=40)
    
    # Viagem IDA
    dia_viagem_ida = models.PositiveSmallIntegerField(
        default=5, help_text="Dia da viagem IDA (1=seg..7=dom)"
    )
    horario_ida = models.TimeField(help_text="Horário de partida IDA")
    
    # Viagem VOLTA
    dia_viagem_volta = models.PositiveSmallIntegerField(
        default=7, help_text="Dia da viagem VOLTA (1=seg..7=dom)"
    )
    horario_volta = models.TimeField(help_text="Horário de partida VOLTA")

    # Janela de inscrição (recorrência semanal)
    dia_abertura = models.PositiveSmallIntegerField(help_text="1=seg ... 7=dom")
    hora_abertura = models.TimeField()
    dia_fechamento = models.PositiveSmallIntegerField(help_text="1=seg ... 7=dom")
    hora_fechamento = models.TimeField()

    # Janela de gerenciamento (alterar ponto / cancelar trecho)
    # Fecha X minutos antes do horário da viagem, reabre Y minutos após
    minutos_fechar_antes_ida = models.PositiveIntegerField(
        default=30,
        help_text="Minutos antes do horário de IDA em que o gerenciamento fecha"
    )
    minutos_reabrir_apos_ida = models.PositiveIntegerField(
        default=60,
        help_text="Minutos após o horário de IDA em que o gerenciamento reabre"
    )
    minutos_fechar_antes_volta = models.PositiveIntegerField(
        default=30,
        help_text="Minutos antes do horário de VOLTA em que o gerenciamento fecha"
    )
    minutos_reabrir_apos_volta = models.PositiveIntegerField(
        default=60,
        help_text="Minutos após o horário de VOLTA em que o gerenciamento reabre"
    )

    # Reset automático da lista de inscrições
    RESET_MODE_CHOICES = [
        ('antes_abertura', 'X minutos antes da abertura do formulário'),
        ('horario_fixo', 'Horário fixo em dia específico'),
    ]
    reset_mode = models.CharField(
        max_length=15, choices=RESET_MODE_CHOICES, default='antes_abertura',
        help_text="Modo de reset automático da lista"
    )
    reset_minutos_antes_abertura = models.PositiveIntegerField(
        default=60,
        help_text="Minutos antes da abertura do formulário para zerar a lista"
    )
    reset_dia = models.PositiveSmallIntegerField(
        null=True, blank=True,
        help_text="Dia da semana para reset (1=seg..7=dom). Usado no modo horario_fixo"
    )
    reset_hora = models.TimeField(
        null=True, blank=True,
        help_text="Horário do reset. Usado no modo horario_fixo"
    )

    # Override manual do formulário (None = segue horário automático)
    OVERRIDE_CHOICES = [
        ('', 'Automático (segue horário)'),
        ('aberto', 'Forçar ABERTO'),
        ('fechado', 'Forçar FECHADO'),
    ]
    override_janela = models.CharField(
        max_length=7, choices=OVERRIDE_CHOICES, default='', blank=True,
        help_text="Força abertura/fechamento manual do formulário, ignorando horários"
    )

    # Modo férias — fecha tudo e exibe data de retorno
    modo_ferias = models.BooleanField(
        default=False,
        help_text="Quando ativo, o formulário fica fechado e exibe a data de retorno"
    )
    ferias_retorno = models.DateField(
        null=True, blank=True,
        help_text="Data prevista para reabertura do sistema após as férias"
    )

    # Senha do motorista (acesso ao painel /motorista/)
    senha_motorista = models.CharField(
        max_length=100, blank=True, default='',
        help_text="Senha para acesso ao painel do motorista. Deixe vazio para desativar."
    )

    # Política de faltas e punição
    limite_faltas = models.PositiveIntegerField(
        default=3,
        help_text="Número de faltas acumuladas para gerar suspensão no ciclo seguinte"
    )

    # Identidade visual (logo e favicon customizáveis)
    logo = models.ImageField(
        upload_to='branding/', blank=True, null=True,
        help_text="Logo exibida no login e navegação. PNG/JPG recomendado."
    )
    favicon = models.ImageField(
        upload_to='branding/', blank=True, null=True,
        help_text="Ícone da aba do navegador. PNG recomendado (ex: 32x32 ou 512x512)."
    )
    logo_municipio = models.ImageField(
        upload_to='branding/', blank=True, null=True,
        help_text="Brasão/logo do município exibido nas listas de passageiros exportadas."
    )

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Configuração do Ônibus'
        verbose_name_plural = 'Configurações do Ônibus'

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        return cls.objects.filter(pk=1).first()


class PontoEmbarque(models.Model):
    """Ponto de embarque/desembarque gerenciado pelo admin."""

    class Trecho(models.TextChoices):
        IDA = 'ida', 'IDA'
        VOLTA = 'volta', 'VOLTA'
        AMBOS = 'ambos', 'Ambos'

    nome = models.CharField(max_length=100)
    trecho = models.CharField(max_length=5, choices=Trecho.choices)
    ordem = models.PositiveIntegerField(default=0)
    ativo = models.BooleanField(default=True)

    class Meta:
        ordering = ['ordem', 'nome']
        unique_together = [('nome', 'trecho')]
        verbose_name = 'Ponto de Embarque'
        verbose_name_plural = 'Pontos de Embarque'

    def __str__(self):
        return f'{self.nome} ({self.get_trecho_display()})'

    @classmethod
    def ativos_ida(cls):
        return cls.objects.filter(ativo=True, trecho__in=['ida', 'ambos'])

    @classmethod
    def ativos_volta(cls):
        return cls.objects.filter(ativo=True, trecho__in=['volta', 'ambos'])


class Inscricao(models.Model):
    """Inscrição semanal do aluno no ônibus."""

    class Status(models.TextChoices):
        CONFIRMADO = 'confirmado', 'Confirmado'
        LISTA_ESPERA = 'lista_espera', 'Lista de Espera'
        CANCELADO = 'cancelado', 'Cancelado'

    perfil = models.ForeignKey(
        'accounts.Perfil', on_delete=models.CASCADE, related_name='inscricoes'
    )
    ponto_ida = models.ForeignKey(
        PontoEmbarque, on_delete=models.SET_NULL, null=True, blank=True, related_name='inscricoes_ida'
    )
    ponto_volta = models.ForeignKey(
        PontoEmbarque, on_delete=models.SET_NULL, null=True, blank=True, related_name='inscricoes_volta'
    )
    status_ida = models.CharField(max_length=12, choices=Status.choices, blank=True)
    status_volta = models.CharField(max_length=12, choices=Status.choices, blank=True)
    ordem_chegada_ida = models.DateTimeField(null=True, blank=True)
    ordem_chegada_volta = models.DateTimeField(null=True, blank=True)
    promovido_em = models.DateTimeField(null=True, blank=True, help_text="Quando foi promovido da lista de espera")
    motivo_cancelamento = models.CharField(max_length=200, blank=True, help_text="Motivo opcional do cancelamento")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Inscrição'
        verbose_name_plural = 'Inscrições'
        constraints = [
            models.UniqueConstraint(fields=['perfil'], name='unique_inscricao_por_perfil')
        ]
        indexes = [
            models.Index(fields=['status_ida'], name='idx_inscricao_status_ida'),
            models.Index(fields=['status_volta'], name='idx_inscricao_status_volta'),
        ]

    def clean(self):
        super().clean()
        if self.perfil_id:
            from attendance.services import PunishmentEngine
            if PunishmentEngine.is_punido(self.perfil):
                if (self.ponto_ida_id and self.status_ida in ('confirmado', 'lista_espera')) or \
                   (self.ponto_volta_id and self.status_volta in ('confirmado', 'lista_espera')):
                    from django.core.exceptions import ValidationError
                    raise ValidationError("Passageiro está suspenso temporariamente e não pode se inscrever para viagens.")

    def __str__(self):
        return f'{self.perfil} - IDA:{self.status_ida} VOLTA:{self.status_volta}'


class TipoDocumento(models.Model):
    """Tipo de documento configurável pelo admin (ex: RG, Comprovante de Endereço)."""

    class FormatoAceito(models.TextChoices):
        IMAGEM = 'imagem', 'Imagem (JPG, PNG)'
        PDF = 'pdf', 'PDF'
        AMBOS = 'ambos', 'Imagem ou PDF'

    class Politica(models.TextChoices):
        TODOS = 'todos', 'Todos (trava aprovados até enviar)'
        NOVOS = 'novos', 'Apenas novos cadastros'
        PROXIMO_RESET = 'proximo_reset', 'Exigido no próximo reset semestral'

    nome = models.CharField(max_length=100)
    descricao = models.CharField(max_length=300, blank=True, help_text="Texto de ajuda para o aluno")
    formato_aceito = models.CharField(max_length=6, choices=FormatoAceito.choices, default=FormatoAceito.AMBOS)
    politica = models.CharField(max_length=14, choices=Politica.choices, default=Politica.NOVOS)
    obrigatorio = models.BooleanField(default=True)
    ativo = models.BooleanField(default=True)
    ordem = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Tipo de Documento'
        verbose_name_plural = 'Tipos de Documento'
        ordering = ['ordem', 'nome']

    def __str__(self):
        return self.nome

    @property
    def extensoes_aceitas(self):
        """Retorna string de extensões para o atributo accept do input file."""
        if self.formato_aceito == 'imagem':
            return '.jpg,.jpeg,.png'
        elif self.formato_aceito == 'pdf':
            return '.pdf'
        return '.jpg,.jpeg,.png,.pdf'

    @property
    def mimes_aceitos(self):
        """Retorna set de MIME types aceitos."""
        if self.formato_aceito == 'imagem':
            return {'image/jpeg', 'image/png'}
        elif self.formato_aceito == 'pdf':
            return {'application/pdf'}
        return {'image/jpeg', 'image/png', 'application/pdf'}


class FAQ(models.Model):
    """Tópico de FAQ/Guia editável pelo admin, visível sem login."""

    titulo = models.CharField(max_length=200)
    conteudo = models.TextField(help_text="Conteúdo do tópico (texto simples ou com quebras de linha)")
    ordem = models.PositiveIntegerField(default=0)
    ativo = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'FAQ'
        verbose_name_plural = 'FAQs'
        ordering = ['ordem', 'created_at']

    def __str__(self):
        return self.titulo
