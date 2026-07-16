# Generated manually (libmagic unavailable in this dev environment)

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0011_inscricao_promovido_motivo'),
    ]

    operations = [
        migrations.AddField(
            model_name='configuracaoonibus',
            name='logo',
            field=models.ImageField(
                blank=True, null=True, upload_to='branding/',
                help_text='Logo exibida no login e navegação. PNG/JPG recomendado.',
            ),
        ),
        migrations.AddField(
            model_name='configuracaoonibus',
            name='favicon',
            field=models.ImageField(
                blank=True, null=True, upload_to='branding/',
                help_text='Ícone da aba do navegador. PNG recomendado (ex: 32x32 ou 512x512).',
            ),
        ),
    ]
