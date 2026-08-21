# Generated manually

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0016_remove_inscricao_idx_inscricao_status_ida_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='configuracaoonibus',
            name='logo_municipio',
            field=models.ImageField(
                blank=True, null=True, upload_to='branding/',
                help_text='Brasão/logo do município exibido nas listas de passageiros exportadas.',
            ),
        ),
    ]
