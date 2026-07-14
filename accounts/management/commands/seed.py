from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import time
from accounts.models import Perfil
from core.models import ConfiguracaoOnibus, PontoEmbarque, Inscricao


class Command(BaseCommand):
    help = 'Popula banco com dados de teste'

    def handle(self, *args, **options):
        self.stdout.write('Criando dados de teste...')

        # 26.2 Admin
        admin_user, _ = User.objects.get_or_create(
            email='admin@nimbus.com',
            defaults={'username': 'admin', 'is_staff': True, 'is_superuser': True}
        )
        admin_user.set_password('admin123')
        admin_user.save()
        admin_perfil = admin_user.perfil
        admin_perfil.nome_completo = 'Administrador Nimbus'
        admin_perfil.role = 'admin'
        admin_perfil.status_analise = 'aprovado'
        admin_perfil.cpf = '00000000000'
        admin_perfil.instituicao = 'UFC'
        admin_perfil.curso = 'Administração'
        admin_perfil.ano_ingresso = 2020
        admin_perfil.ano_formatura = 2025
        admin_perfil.save()

        # 26.3 Alunos
        alunos_data = [
            {'email': 'joao@aluno.com', 'nome': 'João Silva', 'cpf': '11111111111', 'status': 'aprovado', 'inst': 'UFC', 'curso': 'Engenharia'},
            {'email': 'maria@aluno.com', 'nome': 'Maria Santos', 'cpf': '22222222222', 'status': 'aprovado', 'inst': 'UNIFOR', 'curso': 'Direito'},
            {'email': 'pedro@aluno.com', 'nome': 'Pedro Costa', 'cpf': '33333333333', 'status': 'pendente', 'inst': 'UFC', 'curso': 'Medicina'},
            {'email': 'ana@aluno.com', 'nome': 'Ana Oliveira', 'cpf': '44444444444', 'status': 'reprovado', 'inst': 'UECE', 'curso': 'Letras'},
            {'email': 'lucas@aluno.com', 'nome': 'Lucas Ferreira', 'cpf': None, 'status': 'incompleto', 'inst': '', 'curso': ''},
        ]

        for data in alunos_data:
            user, _ = User.objects.get_or_create(
                email=data['email'],
                defaults={'username': data['email'].split('@')[0]}
            )
            user.set_password('aluno123')
            user.save()
            perfil = user.perfil
            perfil.nome_completo = data['nome']
            perfil.cpf = data['cpf']
            perfil.status_analise = data['status']
            perfil.instituicao = data['inst']
            perfil.curso = data['curso']
            perfil.ano_ingresso = 2022 if data['inst'] else None
            perfil.ano_formatura = 2026 if data['inst'] else None
            if data['status'] == 'reprovado':
                perfil.motivo_rejeicao = 'Documento ilegível; Comprovante desatualizado'
            perfil.save()

        # 26.4 ConfiguracaoOnibus
        ConfiguracaoOnibus.objects.update_or_create(
            pk=1,
            defaults={
                'capacidade': 40,
                'horario_ida': time(7, 0),
                'horario_volta': time(17, 30),
                'dia_abertura': 7,  # Domingo
                'hora_abertura': time(18, 0),
                'dia_fechamento': 1,  # Segunda
                'hora_fechamento': time(12, 0),
            }
        )

        # 26.5 PontoEmbarque
        pontos = [
            ('Pici', 'ambos', 0),
            ('Benfica', 'ambos', 1),
            ('Centro', 'ambos', 2),
            ('Messejana', 'ambos', 3),
        ]
        for nome, trecho, ordem in pontos:
            PontoEmbarque.objects.get_or_create(
                nome=nome, trecho=trecho,
                defaults={'ordem': ordem, 'ativo': True}
            )

        # 26.6 Inscrições para alunos aprovados
        joao_perfil = User.objects.get(email='joao@aluno.com').perfil
        maria_perfil = User.objects.get(email='maria@aluno.com').perfil
        pici = PontoEmbarque.objects.get(nome='Pici', trecho='ambos')
        benfica = PontoEmbarque.objects.get(nome='Benfica', trecho='ambos')

        Inscricao.objects.get_or_create(
            perfil=joao_perfil,
            defaults={
                'ponto_ida': pici,
                'ponto_volta': pici,
                'status_ida': 'confirmado',
                'status_volta': 'confirmado',
                'ordem_chegada_ida': timezone.now(),
                'ordem_chegada_volta': timezone.now(),
            }
        )
        Inscricao.objects.get_or_create(
            perfil=maria_perfil,
            defaults={
                'ponto_ida': benfica,
                'ponto_volta': benfica,
                'status_ida': 'confirmado',
                'status_volta': 'confirmado',
                'ordem_chegada_ida': timezone.now(),
                'ordem_chegada_volta': timezone.now(),
            }
        )

        self.stdout.write(self.style.SUCCESS('Dados de teste criados com sucesso!'))
