from django.core.management.base import BaseCommand
from accounts.models import Conquista


CONQUISTAS = [
    # === Milestones de presença ===
    {'criterio': 'primeira_viagem', 'nome': 'Primeira Viagem', 'descricao': 'Completou sua primeira viagem sem falta.', 'icone': 'rocket'},
    {'criterio': 'primeiro_semestre', 'nome': 'Calouro', 'descricao': 'Completou seu primeiro mês usando o Nimbus.', 'icone': 'sparkle'},
    {'criterio': 'veterano', 'nome': 'Veterano', 'descricao': '10 presenças registradas.', 'icone': 'star'},
    {'criterio': 'cinquenta_viagens', 'nome': 'Meio Centenário', 'descricao': '50 presenças registradas.', 'icone': 'gem'},
    {'criterio': 'cem_viagens', 'nome': 'Centenário', 'descricao': '100 presenças registradas.', 'icone': 'diamond'},
    {'criterio': 'invicto', 'nome': 'Invicto', 'descricao': '20 presenças sem nenhuma falta.', 'icone': 'shield'},
    {'criterio': 'semestre_perfeito', 'nome': 'Semestre Perfeito', 'descricao': 'Terminou um semestre inteiro sem nenhuma falta.', 'icone': 'medal'},
    {'criterio': 'primeiro_mes_perfeito', 'nome': 'Mês de Ouro', 'descricao': '4 semanas seguidas sem falta no primeiro mês.', 'icone': 'award'},

    # === Streaks ===
    {'criterio': 'streak_3', 'nome': 'Pontual', 'descricao': '3 semanas consecutivas sem falta.', 'icone': 'flame'},
    {'criterio': 'streak_5', 'nome': 'Dedicado', 'descricao': '5 semanas consecutivas sem falta.', 'icone': 'trophy'},
    {'criterio': 'streak_10', 'nome': 'Lendário', 'descricao': '10 semanas consecutivas sem falta.', 'icone': 'crown'},
    {'criterio': 'streak_20', 'nome': 'Inabalável', 'descricao': '20 semanas consecutivas sem falta.', 'icone': 'mountain'},

    # === Engraçadas / Situacionais ===
    {'criterio': 'madrugador', 'nome': 'Madrugador', 'descricao': 'Se inscreveu nos primeiros 60 segundos da abertura.', 'icone': 'zap'},
    {'criterio': 'madrugador_3x', 'nome': 'Relâmpago', 'descricao': 'Se inscreveu nos primeiros 60s por 3 semanas seguidas.', 'icone': 'bolt'},
    {'criterio': 'quase_perdeu', 'nome': 'Por um Fio', 'descricao': 'Se inscreveu faltando menos de 5 minutos pro fechamento.', 'icone': 'scissors'},
    {'criterio': 'ultima_vaga', 'nome': 'Último a Bordo', 'descricao': 'Pegou a última vaga disponível.', 'icone': 'door'},
    {'criterio': 'fila_promovido', 'nome': 'Promovido', 'descricao': 'Saiu da lista de espera e foi confirmado.', 'icone': 'trending-up'},
    {'criterio': 'cancelou_e_voltou', 'nome': 'Indeciso', 'descricao': 'Cancelou e se inscreveu de novo na mesma semana.', 'icone': 'shuffle'},
    {'criterio': 'meia_noite', 'nome': 'Coruja', 'descricao': 'Se inscreveu entre meia-noite e 5h da manhã.', 'icone': 'moon'},

    # === Resiliência ===
    {'criterio': 'sobrevivente', 'nome': 'Sobrevivente', 'descricao': 'Voltou após uma punição e não faltou mais.', 'icone': 'heart'},
    {'criterio': 'resiliente', 'nome': 'Resiliente', 'descricao': 'Reconstruiu um streak de 3+ após perdê-lo.', 'icone': 'refresh'},
    {'criterio': 'faltou_voltou', 'nome': 'Ave Fênix', 'descricao': 'Levou falta mas não faltou mais por 5 semanas.', 'icone': 'sunrise'},

    # === Sociais / Engajamento ===
    {'criterio': 'ida_e_volta', 'nome': 'Completo', 'descricao': 'Sempre se inscreve em IDA e VOLTA.', 'icone': 'repeat'},
    {'criterio': 'fiel', 'nome': 'Fiel', 'descricao': 'Usou o mesmo ponto de embarque por 5 semanas seguidas.', 'icone': 'anchor'},
    {'criterio': 'todo_mundo_junto', 'nome': 'Lotação Máxima', 'descricao': 'Viajou em uma semana com o ônibus 100% cheio.', 'icone': 'users'},
    {'criterio': 'pioneiro', 'nome': 'Pioneiro', 'descricao': 'Um dos primeiros 10 alunos cadastrados no sistema.', 'icone': 'flag'},
    {'criterio': 'semestre_completo', 'nome': 'Formando', 'descricao': 'Completou todas as semanas de um semestre.', 'icone': 'graduation'},

    # === Secretas ===
    {'criterio': 'maior_streak_sistema', 'nome': 'Recordista', 'descricao': 'Tem o maior streak entre todos os alunos.', 'icone': 'target'},
    {'criterio': 'todas_conquistas', 'nome': 'Colecionador', 'descricao': 'Desbloqueou todas as outras conquistas.', 'icone': 'package'},
]


class Command(BaseCommand):
    help = 'Cria/atualiza conquistas padrão no banco.'

    def handle(self, *args, **options):
        created = 0
        updated = 0
        for data in CONQUISTAS:
            obj, was_created = Conquista.objects.get_or_create(
                criterio=data['criterio'],
                defaults={
                    'nome': data['nome'],
                    'descricao': data['descricao'],
                    'icone': data['icone'],
                }
            )
            if was_created:
                created += 1
            else:
                # Atualiza nome/descricao/icone se mudou
                changed = False
                if obj.nome != data['nome']:
                    obj.nome = data['nome']
                    changed = True
                if obj.descricao != data['descricao']:
                    obj.descricao = data['descricao']
                    changed = True
                if obj.icone != data['icone']:
                    obj.icone = data['icone']
                    changed = True
                if changed:
                    obj.save()
                    updated += 1

        self.stdout.write(self.style.SUCCESS(
            f'{created} conquistas criadas, {updated} atualizadas. '
            f'Total: {Conquista.objects.count()} conquistas no sistema.'
        ))
