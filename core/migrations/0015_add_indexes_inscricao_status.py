"""
Add database indexes on frequently filtered fields for performance.
Non-destructive: only creates indexes, does not alter data.
"""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0014_modo_ferias'),
    ]

    operations = [
        migrations.AddIndex(
            model_name='inscricao',
            index=models.Index(fields=['status_ida'], name='idx_inscricao_status_ida'),
        ),
        migrations.AddIndex(
            model_name='inscricao',
            index=models.Index(fields=['status_volta'], name='idx_inscricao_status_volta'),
        ),
    ]
