from django.db import models
from django.utils import timezone
from datetime import timedelta


class Chamada(models.Model):
    """Registro individual de presença no embarque."""

    class Trecho(models.TextChoices):
        IDA = 'ida', 'IDA'
        VOLTA = 'volta', 'VOLTA'

    perfil = models.ForeignKey('accounts.Perfil', on_delete=models.CASCADE, related_name='chamadas')
    trecho = models.CharField(max_length=5, choices=Trecho.choices)
    presente = models.BooleanField(default=False)
    registrado_por = models.ForeignKey('accounts.Perfil', on_delete=models.SET_NULL, null=True, related_name='chamadas_registradas')
    timestamp = models.DateTimeField(auto_now=True)
    consolidada = models.BooleanField(default=False)
    consolidada_em = models.DateTimeField(null=True, blank=True)
    consolidada_por = models.ForeignKey('accounts.Perfil', on_delete=models.SET_NULL, null=True, blank=True, related_name='consolidacoes')

    class Meta:
        verbose_name = 'Chamada'
        verbose_name_plural = 'Chamadas'
        constraints = [
            models.UniqueConstraint(
                fields=['perfil', 'trecho'],
                condition=models.Q(consolidada=False),
                name='unique_chamada_ativa_por_perfil_trecho',
            ),
        ]

    def __str__(self):
        return f'{self.perfil} [{self.trecho}] {"✓" if self.presente else "✗"}'


class Falta(models.Model):
    """Registro de ausência após consolidação da chamada."""

    perfil = models.ForeignKey('accounts.Perfil', on_delete=models.CASCADE, related_name='faltas')
    trecho = models.CharField(max_length=5, choices=Chamada.Trecho.choices)
    data_falta = models.DateField()
    data_expiracao = models.DateField(help_text="data_falta + 30 dias")
    consumida_por_punicao = models.BooleanField(
        default=False,
        help_text="True se esta falta já foi contabilizada em uma punição"
    )
    removida = models.BooleanField(default=False)
    removida_por = models.ForeignKey('accounts.Perfil', on_delete=models.SET_NULL, null=True, blank=True, related_name='faltas_removidas')
    motivo_remocao = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Falta'
        verbose_name_plural = 'Faltas'
        indexes = [
            models.Index(fields=['perfil', 'data_expiracao'], name='idx_falta_perfil_expiracao'),
        ]

    def save(self, *args, **kwargs):
        if not self.data_expiracao:
            self.data_expiracao = self.data_falta + timedelta(days=30)
        super().save(*args, **kwargs)

    @property
    def is_ativa(self):
        today = timezone.localdate()
        return today <= self.data_expiracao and not self.consumida_por_punicao and not self.removida


class Punicao(models.Model):
    """Bloqueio por ciclo operacional semanal (Ida e Volta) por acúmulo de faltas."""

    perfil = models.ForeignKey('accounts.Perfil', on_delete=models.CASCADE, related_name='punicoes')
    data_inicio = models.DateField()
    data_fim = models.DateField(help_text="Encerramento do ciclo punitivo (domingo da semana subsequente)")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Punição'
        verbose_name_plural = 'Punições'

    def save(self, *args, **kwargs):
        if not self.data_fim:
            from .services import PunishmentEngine
            self.data_fim = PunishmentEngine.calcular_fim_punicao(self.data_inicio)
        super().save(*args, **kwargs)

    @property
    def is_ativa(self):
        return timezone.localdate() <= self.data_fim
