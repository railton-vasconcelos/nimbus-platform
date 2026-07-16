from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0011_whatsapp'),
        ('admin_panel', '0003_alter_auditlog_acao'),
    ]

    operations = [
        migrations.CreateModel(
            name='ActivityLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('tipo', models.CharField(choices=[('inscricao', 'Inscrição'), ('cancelamento', 'Cancelamento'), ('conquista', 'Conquista'), ('falta', 'Falta'), ('consolidacao', 'Consolidação'), ('login', 'Login'), ('cadastro', 'Cadastro'), ('aprovacao', 'Aprovação'), ('reprovacao', 'Reprovação'), ('promocao', 'Promoção Fila'), ('punicao', 'Punição'), ('admin_action', 'Ação Admin')], max_length=15)),
                ('descricao', models.CharField(max_length=300)),
                ('ip', models.GenericIPAddressField(blank=True, null=True)),
                ('timestamp', models.DateTimeField(auto_now_add=True)),
                ('perfil', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='activity_logs', to='accounts.perfil')),
            ],
            options={
                'verbose_name': 'Log de Atividade',
                'verbose_name_plural': 'Logs de Atividade',
                'ordering': ['-timestamp'],
                'indexes': [
                    models.Index(fields=['-timestamp'], name='admin_panel_ac_timesta_idx'),
                    models.Index(fields=['perfil', '-timestamp'], name='admin_panel_ac_perfil_idx'),
                    models.Index(fields=['tipo', '-timestamp'], name='admin_panel_ac_tipo_idx'),
                ],
            },
        ),
        migrations.CreateModel(
            name='ViagemSemanal',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('data', models.DateField()),
                ('trecho', models.CharField(max_length=5)),
                ('total_confirmados', models.PositiveIntegerField(default=0)),
                ('total_presentes', models.PositiveIntegerField(default=0)),
                ('total_ausentes', models.PositiveIntegerField(default=0)),
                ('total_cancelados', models.PositiveIntegerField(default=0)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('consolidado_por', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='accounts.perfil')),
            ],
            options={
                'verbose_name': 'Viagem Semanal',
                'verbose_name_plural': 'Viagens Semanais',
                'ordering': ['-data', 'trecho'],
                'unique_together': {('data', 'trecho')},
            },
        ),
        migrations.CreateModel(
            name='RelatorioGerado',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('titulo', models.CharField(max_length=200)),
                ('periodo_inicio', models.DateField()),
                ('periodo_fim', models.DateField()),
                ('arquivo', models.CharField(help_text='Nome do arquivo em data/uploads/relatorios/', max_length=500)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('gerado_por', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to='accounts.perfil')),
            ],
            options={
                'verbose_name': 'Relatório Gerado',
                'verbose_name_plural': 'Relatórios Gerados',
                'ordering': ['-created_at'],
            },
        ),
    ]
