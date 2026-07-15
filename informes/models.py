from django.db import models


class Informe(models.Model):
    """Comunicado/informe publicado pela administração."""

    class Prioridade(models.TextChoices):
        NORMAL = 'normal', 'Normal (verde)'
        IMPORTANTE = 'importante', 'Importante (amarelo)'
        URGENTE = 'urgente', 'Urgente (vermelho)'

    titulo = models.CharField(max_length=200)
    conteudo = models.TextField()
    prioridade = models.CharField(max_length=10, choices=Prioridade.choices, default=Prioridade.NORMAL)
    publicado_em = models.DateTimeField(auto_now_add=True)
    ativo = models.BooleanField(default=True)  # soft-delete
    autor = models.ForeignKey(
        'accounts.Perfil',
        on_delete=models.SET_NULL,
        null=True,
        related_name='informes_criados',
    )

    class Meta:
        verbose_name = 'Informe'
        verbose_name_plural = 'Informes'
        ordering = ['-publicado_em']

    def __str__(self):
        return self.titulo


class InformeRead(models.Model):
    """Registro de leitura de informe por um perfil."""

    perfil = models.ForeignKey(
        'accounts.Perfil',
        on_delete=models.CASCADE,
        related_name='informes_lidos',
    )
    informe = models.ForeignKey(
        Informe,
        on_delete=models.CASCADE,
        related_name='leituras',
    )
    lido_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('perfil', 'informe')]
        verbose_name = 'Leitura de Informe'
        verbose_name_plural = 'Leituras de Informes'

    def __str__(self):
        return f'{self.perfil} leu {self.informe}'
