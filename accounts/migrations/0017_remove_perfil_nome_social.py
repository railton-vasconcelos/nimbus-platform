"""Remove o campo nome_social do modelo Perfil."""

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0015_add_index_perfil_status_analise'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='perfil',
            name='nome_social',
        ),
    ]
