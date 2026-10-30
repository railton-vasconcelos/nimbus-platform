from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0018_add_senha_motorista'),
    ]

    operations = [
        migrations.AddField(
            model_name='configuracaoonibus',
            name='limite_faltas',
            field=models.PositiveIntegerField(
                default=3,
                help_text='Número de faltas acumuladas para gerar suspensão no ciclo seguinte',
            ),
        ),
    ]

