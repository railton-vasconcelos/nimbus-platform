from django.db import models
from django.contrib.auth.models import User


class Perfil(models.Model):
    """Perfil estendido do usuário com dados acadêmicos e controle de acesso."""

    class Role(models.TextChoices):
        ESTUDANTE = 'estudante', 'Estudante'
        CHAMADA = 'chamada', 'Só Chamada'
        CHAMADA_ESTUDANTE = 'chamada_est', 'Chamada + Estudante'
        ADMIN = 'admin', 'Administrador'

    class StatusAnalise(models.TextChoices):
        INCOMPLETO = 'incompleto', 'Incompleto'
        PENDENTE = 'pendente', 'Pendente'
        APROVADO = 'aprovado', 'Aprovado'
        APROVADO_PROV = 'aprovado_prov', 'Aprovado Provisório'
        REPROVADO = 'reprovado', 'Reprovado'

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil')
    role = models.CharField(max_length=12, choices=Role.choices, default=Role.ESTUDANTE)
    status_analise = models.CharField(
        max_length=13, choices=StatusAnalise.choices, default=StatusAnalise.INCOMPLETO
    )

    # Dados pessoais
    nome_civil = models.CharField(max_length=150, blank=True, help_text="Nome conforme documento oficial")
    nome_social = models.CharField(max_length=150, blank=True, help_text="Nome pelo qual a pessoa prefere ser chamada (opcional)")
    cpf = models.CharField(max_length=11, unique=True, blank=True, null=True)

    # Dados acadêmicos
    instituicao = models.CharField(max_length=200, blank=True)
    curso = models.CharField(max_length=200, blank=True)
    ano_ingresso = models.CharField(max_length=6, blank=True, default='', help_text="Formato AAAA.S (ex: 2022.1)")
    ano_formatura = models.CharField(max_length=6, blank=True, default='', help_text="Formato AAAA.S (ex: 2026.2)")

    # Documentos (nomes de arquivo em data/uploads/)
    rg_url = models.CharField(max_length=500, blank=True)
    matricula_url = models.CharField(max_length=500, blank=True)

    # Rejeição
    motivo_rejeicao = models.TextField(blank=True)

    # Push notifications
    push_subscription = models.JSONField(null=True, blank=True)

    # Contato
    whatsapp = models.CharField(max_length=13, blank=True, default='', help_text="Número com DDD, apenas dígitos (ex: 85999998888)")

    # Gamificação
    streak_atual = models.PositiveIntegerField(default=0)
    maior_streak = models.PositiveIntegerField(default=0)

    # Controle de reset semestral
    ultimo_reset_at = models.DateTimeField(null=True, blank=True)

    # Exclusão de conta
    exclusao_solicitada_em = models.DateTimeField(null=True, blank=True, help_text="Data em que o aluno solicitou exclusão da conta")
    exclusao_motivo = models.CharField(max_length=300, blank=True, default='')

    # Plataforma de acesso
    ultima_plataforma = models.CharField(max_length=3, blank=True, default='', help_text="app ou web")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Perfil'
        verbose_name_plural = 'Perfis'

    def __str__(self):
        return self.display_name or self.user.email

    @property
    def display_name(self):
        """
        Nome de exibição: retorna nome_social se preenchido, senão nome_civil.
        Usado em todas as interfaces voltadas ao usuário.
        """
        if self.nome_social and self.nome_social.strip():
            return self.nome_social
        return self.nome_civil

    @property
    def nome_completo(self):
        """Alias de retrocompatibilidade — retorna display_name."""
        return self.display_name

    @nome_completo.setter
    def nome_completo(self, value):
        """Setter de retrocompatibilidade — grava em nome_civil."""
        self.nome_civil = value

    @property
    def is_complete(self):
        """Verifica se todos os campos obrigatórios estão preenchidos, incluindo documentos dinâmicos."""
        # Campos básicos
        if not all([
            self.nome_civil,
            self.cpf,
            self.instituicao,
            self.curso,
            self.ano_ingresso,
            self.ano_formatura,
        ]):
            return False

        # Documentos dinâmicos obrigatórios
        from core.models import TipoDocumento
        tipos_obrigatorios = TipoDocumento.objects.filter(ativo=True, obrigatorio=True)

        for tipo in tipos_obrigatorios:
            if not self._documento_exigido(tipo):
                continue
            if not self.documentos.filter(tipo_documento=tipo).exists():
                return False

        return True

    def _documento_exigido(self, tipo):
        """Verifica se este tipo de documento é exigido para este perfil baseado na política."""
        if tipo.politica == 'todos':
            return True
        elif tipo.politica == 'novos':
            # Só exigido se o perfil foi criado após o tipo
            return self.created_at >= tipo.created_at
        elif tipo.politica == 'proximo_reset':
            # Exigido se o perfil foi resetado após a criação do tipo
            if not self.ultimo_reset_at:
                return False
            return self.ultimo_reset_at >= tipo.created_at
        return False

    @property
    def cpf_mascarado(self):
        """Retorna CPF no formato ***.XXX.XXX-** (6 dígitos centrais visíveis)."""
        if not self.cpf or len(self.cpf) != 11:
            return ''
        return f'***.{self.cpf[3:6]}.{self.cpf[6:9]}-**'


class Conquista(models.Model):
    """Conquista desbloqueável por alunos."""

    nome = models.CharField(max_length=100)
    descricao = models.CharField(max_length=300)
    icone = models.CharField(max_length=50, help_text="Nome do ícone SVG")
    criterio = models.CharField(max_length=50, unique=True, help_text="Chave interna usada no código")

    class Meta:
        verbose_name = 'Conquista'
        verbose_name_plural = 'Conquistas'
        ordering = ['nome']

    def __str__(self):
        return self.nome


class ConquistaAluno(models.Model):
    """Registro de conquista obtida por um aluno."""

    perfil = models.ForeignKey(Perfil, on_delete=models.CASCADE, related_name='conquistas')
    conquista = models.ForeignKey(Conquista, on_delete=models.CASCADE, related_name='alunos')
    data_obtida = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('perfil', 'conquista')]
        verbose_name = 'Conquista do Aluno'
        verbose_name_plural = 'Conquistas dos Alunos'

    def __str__(self):
        return f'{self.perfil} — {self.conquista}'


class EmailVerificationToken(models.Model):
    """Token para verificação de e-mail no registro."""

    import uuid as _uuid

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='email_tokens')
    token = models.UUIDField(default=_uuid.uuid4, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    used = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Token de Verificação de Email'
        verbose_name_plural = 'Tokens de Verificação de Email'

    def __str__(self):
        return f'{self.user.email} — {self.token}'

    @property
    def is_expired(self):
        """Token expira em 24 horas."""
        from django.utils import timezone
        from datetime import timedelta
        return timezone.now() > self.created_at + timedelta(hours=24)

    @property
    def is_valid(self):
        """Token é válido se não foi usado e não expirou."""
        return not self.used and not self.is_expired


class DocumentoAluno(models.Model):
    """Documento enviado pelo aluno vinculado a um TipoDocumento."""

    perfil = models.ForeignKey(Perfil, on_delete=models.CASCADE, related_name='documentos')
    tipo_documento = models.ForeignKey(
        'core.TipoDocumento', on_delete=models.CASCADE, related_name='documentos_alunos'
    )
    arquivo_url = models.CharField(max_length=500, help_text="Nome do arquivo em data/uploads/")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Documento do Aluno'
        verbose_name_plural = 'Documentos dos Alunos'
        constraints = [
            models.UniqueConstraint(fields=['perfil', 'tipo_documento'], name='unique_doc_per_tipo')
        ]

    def __str__(self):
        return f'{self.perfil} — {self.tipo_documento.nome}'
