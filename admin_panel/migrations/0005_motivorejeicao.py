from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('admin_panel', '0004_activitylog_viagemsemanal_relatoriogenado'),
    ]

    operations = [
        migrations.CreateModel(
            name='MotivoRejeicao',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('texto', models.CharField(max_length=200)),
                ('ativo', models.BooleanField(default=True)),
                ('ordem', models.PositiveIntegerField(default=0)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'verbose_name': 'Motivo de Rejeição',
                'verbose_name_plural': 'Motivos de Rejeição',
                'ordering': ['ordem', 'texto'],
            },
        ),
    ]
