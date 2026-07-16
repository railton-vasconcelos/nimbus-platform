from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0013_faq'),
    ]

    operations = [
        migrations.AddField(
            model_name='configuracaoonibus',
            name='modo_ferias',
            field=models.BooleanField(default=False, help_text='Quando ativo, o formulário fica fechado e exibe a data de retorno'),
        ),
        migrations.AddField(
            model_name='configuracaoonibus',
            name='ferias_retorno',
            field=models.DateField(blank=True, null=True, help_text='Data prevista para reabertura do sistema após as férias'),
        ),
    ]
