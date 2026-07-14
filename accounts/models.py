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
        REPROVADO = 'reprovado', 'Reprovado'

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil')
    role = models.CharField(max_length=12, choices=Role.choices, default=Role.ESTUDANTE)
    status_analise = models.CharField(
        max_length=11, choices=StatusAnalise.choices, default=StatusAnalise.INCOMPLETO
    )

    # Dados pessoais
    nome_completo = models.CharField(max_length=150, blank=True)
    cpf = models.CharField(max_length=11, unique=True, blank=True, null=True)

    # Dados acadêmicos
    instituicao = models.CharField(max_length=200, blank=True)
    curso = models.CharField(max_length=200, blank=True)
    ano_ingresso = models.PositiveIntegerField(null=True, blank=True)
    ano_formatura = models.PositiveIntegerField(null=True, blank=True)

    # Documentos (nomes de arquivo em data/uploads/)
    rg_url = models.CharField(max_length=500, blank=True)
    matricula_url = models.CharField(max_length=500, blank=True)

    # Rejeição
    motivo_rejeicao = models.TextField(blank=True)

    # Push notifications
    push_subscription = models.JSONField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Perfil'
        verbose_name_plural = 'Perfis'

    def __str__(self):
        return self.nome_completo or self.user.email

    @property
    def is_complete(self):
        """Verifica se todos os campos obrigatórios estão preenchidos."""
        return all([
            self.nome_completo,
            self.cpf,
            self.instituicao,
            self.curso,
            self.ano_ingresso,
            self.ano_formatura,
            self.rg_url,
            self.matricula_url,
        ])

    @property
    def cpf_mascarado(self):
        """Retorna CPF no formato ***.XXX.XXX-** (6 dígitos centrais visíveis)."""
        if not self.cpf or len(self.cpf) != 11:
            return ''
        return f'***.{self.cpf[3:6]}.{self.cpf[6:9]}-**'
