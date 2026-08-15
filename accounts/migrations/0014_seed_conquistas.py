"""Data migration to seed achievements (conquistas) into the database."""

from django.db import migrations


CONQUISTAS = [
    {'criterio': 'primeira_viagem', 'nome': 'Primeira Viagem', 'descricao': 'Completou sua primeira viagem sem falta.', 'icone': 'rocket'},
    {'criterio': 'veterano', 'nome': 'Veterano', 'descricao': '10 presenças registradas.', 'icone': 'star'},
    {'criterio': 'invicto', 'nome': 'Invicto', 'descricao': '20 presenças sem nenhuma falta.', 'icone': 'shield'},
    {'criterio': 'madrugador', 'nome': 'Madrugador', 'descricao': 'Se inscreveu nos primeiros segundos da abertura.', 'icone': 'zap'},
    {'criterio': 'streak_3', 'nome': 'Pontual', 'descricao': '3 semanas consecutivas sem falta.', 'icone': 'flame'},
    {'criterio': 'streak_5', 'nome': 'Dedicado', 'descricao': '5 semanas consecutivas sem falta.', 'icone': 'trophy'},
    {'criterio': 'streak_10', 'nome': 'Lendário', 'descricao': '10 semanas consecutivas sem falta.', 'icone': 'crown'},
    {'criterio': 'sobrevivente', 'nome': 'Sobrevivente', 'descricao': 'Voltou após uma punição e não faltou mais.', 'icone': 'heart'},
    {'criterio': 'fiel', 'nome': 'Fiel', 'descricao': 'Usou o mesmo ponto de embarque por 5 semanas seguidas.', 'icone': 'anchor'},
    {'criterio': 'ida_e_volta', 'nome': 'Completo', 'descricao': 'Sempre se inscreve em IDA e VOLTA.', 'icone': 'repeat'},
    {'criterio': 'semestre_perfeito', 'nome': 'Semestre Perfeito', 'descricao': 'Terminou um semestre inteiro sem nenhuma falta.', 'icone': 'medal'},
    {'criterio': 'cinquenta_viagens', 'nome': 'Meio Centenário', 'descricao': '50 presenças registradas.', 'icone': 'gem'},
    {'criterio': 'primeiro_semestre', 'nome': 'Calouro', 'descricao': 'Completou seu primeiro mês usando o Nimbus.', 'icone': 'sparkle'},
    {'criterio': 'resiliente', 'nome': 'Resiliente', 'descricao': 'Reconstruiu um streak de 3+ após perdê-lo.', 'icone': 'refresh'},
]


def seed_conquistas(apps, schema_editor):
    Conquista = apps.get_model('accounts', 'Conquista')
    for data in CONQUISTAS:
        Conquista.objects.get_or_create(
            criterio=data['criterio'],
            defaults={
                'nome': data['nome'],
                'descricao': data['descricao'],
                'icone': data['icone'],
            }
        )


def reverse(apps, schema_editor):
    pass  # Don't delete conquistas on reverse


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0013_ultima_plataforma'),
    ]

    operations = [
        migrations.RunPython(seed_conquistas, reverse),
    ]
