from django.db import migrations


def seed_tipos(apps, schema_editor):
    TipoDocumento = apps.get_model('core', 'TipoDocumento')

    TipoDocumento.objects.get_or_create(
        nome='Identidade (RG)',
        defaults={
            'descricao': 'Foto do RG ou CNH (frente e verso)',
            'formato_aceito': 'ambos',
            'politica': 'todos',
            'obrigatorio': True,
            'ativo': True,
            'ordem': 1,
        }
    )
    TipoDocumento.objects.get_or_create(
        nome='Comprovante de Matrícula',
        defaults={
            'descricao': 'Declaração de matrícula atualizada do semestre',
            'formato_aceito': 'ambos',
            'politica': 'proximo_reset',
            'obrigatorio': True,
            'ativo': True,
            'ordem': 2,
        }
    )


def unseed(apps, schema_editor):
    TipoDocumento = apps.get_model('core', 'TipoDocumento')
    TipoDocumento.objects.filter(
        nome__in=['Identidade (RG)', 'Comprovante de Matrícula']
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0009_dynamic_documents'),
    ]

    operations = [
        migrations.RunPython(seed_tipos, unseed),
    ]
