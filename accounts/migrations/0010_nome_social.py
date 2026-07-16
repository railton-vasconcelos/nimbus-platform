"""Renomeia nome_completo para nome_civil e adiciona nome_social."""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0009_migrate_legacy_docs'),
    ]

    operations = [
        migrations.RenameField(
            model_name='perfil',
            old_name='nome_completo',
            new_name='nome_civil',
        ),
        migrations.AddField(
            model_name='perfil',
            name='nome_social',
            field=models.CharField(
                blank=True, max_length=150,
                help_text='Nome pelo qual a pessoa prefere ser chamada (opcional)',
            ),
        ),
    ]
