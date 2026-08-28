from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0017_configuracaoonibus_logo_municipio'),
    ]

    operations = [
        migrations.AddField(
            model_name='configuracaoonibus',
            name='senha_motorista',
            field=models.CharField(
                blank=True,
                default='',
                help_text='Senha para acesso ao painel do motorista. Deixe vazio para desativar.',
                max_length=100,
            ),
        ),
    ]
