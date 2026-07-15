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
