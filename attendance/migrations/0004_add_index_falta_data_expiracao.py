"""
Add database index on Falta.data_expiracao for performance.
This field is filtered in PunishmentEngine.get_faltas_ativas() on every inscription.
"""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('attendance', '0003_chamada_remove_unique_together_add_conditional'),
    ]

    operations = [
        migrations.AddIndex(
            model_name='falta',
            index=models.Index(fields=['perfil', 'data_expiracao'], name='idx_falta_perfil_expiracao'),
        ),
    ]
