from django.db import models


class AuditLog(models.Model):
    """Log de auditoria para ações administrativas."""

    class Acao(models.TextChoices):
        CONFIG_ALTERADA = 'config_alterada', 'Configuração Alterada'
        ROLE_ALTERADO = 'role_alterado', 'Role Alterado'
        CADASTRO_APROVADO = 'cadastro_aprovado', 'Cadastro Aprovado'
        CADASTRO_REPROVADO = 'cadastro_reprovado', 'Cadastro Reprovado'
        RESET_SEMESTRAL = 'reset_semestral', 'Reset Semestral'
        FALTA_REMOVIDA = 'falta_removida', 'Falta Removida'
        PONTO_CRIADO = 'ponto_criado', 'Ponto Criado'
        PONTO_EDITADO = 'ponto_editado', 'Ponto Editado'
        PONTO_DESATIVADO = 'ponto_desativado', 'Ponto Desativado'
        DOCUMENTO_ACESSADO = 'doc_acessado', 'Documento Acessado'
        CADASTRO_DELETADO = 'cadastro_del', 'Cadastro Deletado'

    executor = models.ForeignKey(
        'accounts.Perfil', on_delete=models.SET_NULL,
        null=True, related_name='audit_logs'
    )
    acao = models.CharField(max_length=20, choices=Acao.choices)
    descricao = models.TextField(help_text="Detalhes: valor anterior → novo")
    alvo_perfil = models.ForeignKey(
        'accounts.Perfil', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='audit_logs_alvo'
    )
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Log de Auditoria'
        verbose_name_plural = 'Logs de Auditoria'
        ordering = ['-timestamp']

    def __str__(self):
        return f'{self.executor} → {self.acao} ({self.timestamp:%d/%m %H:%M})'


class ActivityLog(models.Model):
    """Log de atividade do sistema — retém 3 semanas. Leve e genérico."""

    class Tipo(models.TextChoices):
        INSCRICAO = 'inscricao', 'Inscrição'
        CANCELAMENTO = 'cancelamento', 'Cancelamento'
        CONQUISTA = 'conquista', 'Conquista'
        FALTA = 'falta', 'Falta'
        CONSOLIDACAO = 'consolidacao', 'Consolidação'
        LOGIN = 'login', 'Login'
        CADASTRO = 'cadastro', 'Cadastro'
        APROVACAO = 'aprovacao', 'Aprovação'
        REPROVACAO = 'reprovacao', 'Reprovação'
        PROMOCAO_FILA = 'promocao', 'Promoção Fila'
        PUNICAO = 'punicao', 'Punição'
        ADMIN_ACTION = 'admin_action', 'Ação Admin'

    tipo = models.CharField(max_length=15, choices=Tipo.choices)
    perfil = models.ForeignKey(
        'accounts.Perfil', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='activity_logs'
    )
    descricao = models.CharField(max_length=300)
    ip = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Log de Atividade'
        verbose_name_plural = 'Logs de Atividade'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['-timestamp']),
            models.Index(fields=['perfil', '-timestamp']),
            models.Index(fields=['tipo', '-timestamp']),
        ]

    def __str__(self):
        return f'[{self.tipo}] {self.descricao} ({self.timestamp:%d/%m %H:%M})'


class ViagemSemanal(models.Model):
    """Registro consolidado de cada viagem realizada."""

    data = models.DateField()
    trecho = models.CharField(max_length=5)
    total_confirmados = models.PositiveIntegerField(default=0)
    total_presentes = models.PositiveIntegerField(default=0)
    total_ausentes = models.PositiveIntegerField(default=0)
    total_cancelados = models.PositiveIntegerField(default=0)
    consolidado_por = models.ForeignKey(
        'accounts.Perfil', on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Viagem Semanal'
        verbose_name_plural = 'Viagens Semanais'
        ordering = ['-data', 'trecho']
        unique_together = [('data', 'trecho')]

    def __str__(self):
        return f'{self.data} {self.trecho.upper()} — {self.total_presentes}/{self.total_confirmados}'


class MotivoRejeicao(models.Model):
    """Motivo de rejeição pré-cadastrado para uso rápido ao reprovar cadastros."""

    texto = models.CharField(max_length=200)
    ativo = models.BooleanField(default=True)
    ordem = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Motivo de Rejeição'
        verbose_name_plural = 'Motivos de Rejeição'
        ordering = ['ordem', 'texto']

    def __str__(self):
        return self.texto


class RelatorioGerado(models.Model):
    """Relatório PDF gerado e salvo no sistema."""

    titulo = models.CharField(max_length=200)
    periodo_inicio = models.DateField()
    periodo_fim = models.DateField()
    arquivo = models.CharField(max_length=500, help_text="Nome do arquivo em data/uploads/relatorios/")
    gerado_por = models.ForeignKey(
        'accounts.Perfil', on_delete=models.SET_NULL, null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Relatório Gerado'
        verbose_name_plural = 'Relatórios Gerados'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.titulo} ({self.periodo_inicio} — {self.periodo_fim})'
