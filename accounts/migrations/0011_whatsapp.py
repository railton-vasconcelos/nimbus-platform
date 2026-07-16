from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0010_nome_social'),
    ]

    operations = [
        migrations.AddField(
            model_name='perfil',
            name='whatsapp',
            field=models.CharField(blank=True, default='', help_text='Número com DDD, apenas dígitos (ex: 85999998888)', max_length=13),
        ),
    ]
