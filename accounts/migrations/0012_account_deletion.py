from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0011_whatsapp'),
    ]

    operations = [
        migrations.AddField(
            model_name='perfil',
            name='exclusao_solicitada_em',
            field=models.DateTimeField(blank=True, help_text='Data em que o aluno solicitou exclusão da conta', null=True),
        ),
        migrations.AddField(
            model_name='perfil',
            name='exclusao_motivo',
            field=models.CharField(blank=True, default='', max_length=300),
        ),
    ]
