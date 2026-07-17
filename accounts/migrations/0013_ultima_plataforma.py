from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0012_account_deletion'),
    ]

    operations = [
        migrations.AddField(
            model_name='perfil',
            name='ultima_plataforma',
            field=models.CharField(blank=True, default='', help_text='app ou web', max_length=3),
        ),
    ]
