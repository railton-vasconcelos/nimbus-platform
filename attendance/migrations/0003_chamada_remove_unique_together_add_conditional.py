"""
Remove unique_together from Chamada and add conditional UniqueConstraint
so only non-consolidated records are unique per (perfil, trecho).
This allows historical consolidated records to coexist with new weekly records.
"""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('attendance', '0002_alter_falta_consumida_por_punicao_and_more'),
    ]

    operations = [
        # Remove the old unique_together constraint
        migrations.AlterUniqueTogether(
            name='chamada',
            unique_together=set(),
        ),
        # Add conditional UniqueConstraint (only non-consolidated are unique)
        migrations.AddConstraint(
            model_name='chamada',
            constraint=models.UniqueConstraint(
                fields=['perfil', 'trecho'],
                condition=models.Q(consolidada=False),
                name='unique_chamada_ativa_por_perfil_trecho',
            ),
        ),
    ]
