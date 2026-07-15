from django.db import migrations


def migrate_legacy(apps, schema_editor):
    """Popula DocumentoAluno a partir dos campos legados rg_url e matricula_url."""
    Perfil = apps.get_model('accounts', 'Perfil')
    DocumentoAluno = apps.get_model('accounts', 'DocumentoAluno')
    TipoDocumento = apps.get_model('core', 'TipoDocumento')

    tipo_rg = TipoDocumento.objects.filter(nome='Identidade (RG)').first()
    tipo_matricula = TipoDocumento.objects.filter(nome='Comprovante de Matrícula').first()

    if not tipo_rg or not tipo_matricula:
        return

    for perfil in Perfil.objects.all():
        if perfil.rg_url:
            DocumentoAluno.objects.get_or_create(
                perfil=perfil,
                tipo_documento=tipo_rg,
                defaults={'arquivo_url': perfil.rg_url}
            )
        if perfil.matricula_url:
            DocumentoAluno.objects.get_or_create(
                perfil=perfil,
                tipo_documento=tipo_matricula,
                defaults={'arquivo_url': perfil.matricula_url}
            )


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0008_dynamic_documents'),
        ('core', '0010_seed_tipos_documento'),
    ]

    operations = [
        migrations.RunPython(migrate_legacy, migrations.RunPython.noop),
    ]
