"""
Add database index on Perfil.status_analise for performance.
This field is filtered in nearly every view (middleware, admin, dashboard).
"""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0014_seed_conquistas'),
    ]

    operations = [
        migrations.AddIndex(
            model_name='perfil',
            index=models.Index(fields=['status_analise'], name='idx_perfil_status_analise'),
        ),
    ]
