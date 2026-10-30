from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0017_remove_perfil_nome_social'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='documentoaluno',
            options={'ordering': ['tipo_documento__ordem', 'created_at', 'id'], 'verbose_name': 'Documento do Aluno', 'verbose_name_plural': 'Documentos dos Alunos'},
        ),
        migrations.RemoveConstraint(
            model_name='documentoaluno',
            name='unique_doc_per_tipo',
        ),
    ]

