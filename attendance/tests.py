from django.test import TestCase
from django.utils import timezone
from django.contrib.auth.models import User
from datetime import date, timedelta

from accounts.models import Perfil
from core.models import ConfiguracaoOnibus, Inscricao, PontoEmbarque
from attendance.models import Falta, Punicao
from attendance.services import PunishmentEngine


class PunishmentEngineTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='teststudent', email='student@test.com', password='pass')
        self.perfil = self.user.perfil
        self.perfil.nome_civil = 'Aluno Teste'
        self.perfil.status_analise = 'aprovado'
        self.perfil.role = 'aluno'
        self.perfil.save()

        self.config = ConfiguracaoOnibus.objects.create(
            pk=1,
            capacidade=40,
            dia_viagem_ida=5,
            horario_ida='22:00',
            dia_viagem_volta=7,
            horario_volta='17:00',
            dia_abertura=1,
            hora_abertura='08:00',
            dia_fechamento=4,
            hora_fechamento='18:00',
            limite_faltas=3,
        )

    def test_calcular_fim_punicao_sexta(self):
        """Falta na Sexta-feira da Semana N bloqueia até o Domingo da Semana N+1."""
        # 2026-10-30 é uma Sexta-feira (isoweekday = 5)
        sexta = date(2026, 10, 30)
        fim = PunishmentEngine.calcular_fim_punicao(sexta)
        # Domingo da Semana N: 2026-11-01
        # Domingo da Semana N+1: 2026-11-08
        self.assertEqual(fim, date(2026, 11, 8))
        self.assertEqual(fim.isoweekday(), 7)

    def test_calcular_fim_punicao_domingo(self):
        """Falta no Domingo da Semana N bloqueia até o Domingo da Semana N+1."""
        # 2026-11-01 é um Domingo (isoweekday = 7)
        domingo = date(2026, 11, 1)
        fim = PunishmentEngine.calcular_fim_punicao(domingo)
        # Domingo da Semana N+1: 2026-11-08
        self.assertEqual(fim, date(2026, 11, 8))
        self.assertEqual(fim.isoweekday(), 7)

    def test_bloqueio_cobre_ida_e_volta_da_semana_seguinte(self):
        """Garante que tanto sexta (ida) quanto domingo (volta) da semana seguinte estão bloqueados."""
        sexta_falta = date(2026, 10, 30)
        fim = PunishmentEngine.calcular_fim_punicao(sexta_falta)

        sexta_seguinte = date(2026, 11, 6)
        domingo_seguinte = date(2026, 11, 8)
        segunda_liberacao = date(2026, 11, 9)

        punicao = Punicao.objects.create(perfil=self.perfil, data_inicio=sexta_falta, data_fim=fim)

        # Na sexta seguinte (ida): ainda punido
        self.assertTrue(sexta_seguinte <= punicao.data_fim)
        # No domingo seguinte (volta): ainda punido
        self.assertTrue(domingo_seguinte <= punicao.data_fim)
        # Na segunda seguinte: punição encerrada
        self.assertFalse(segunda_liberacao <= punicao.data_fim)

    def test_limite_faltas_dinamico(self):
        """ConfiguracaoOnibus.limite_faltas dita quando a suspensão é aplicada."""
        self.config.limite_faltas = 2
        self.config.save()

        self.assertEqual(PunishmentEngine.get_limite_faltas(), 2)

        # 1ª falta
        PunishmentEngine.registrar_falta(self.perfil, 'ida')
        self.assertFalse(PunishmentEngine.is_punido(self.perfil))

        # 2ª falta -> atinge limite 2 e gera punição
        PunishmentEngine.registrar_falta(self.perfil, 'volta')
        self.assertTrue(PunishmentEngine.is_punido(self.perfil))

    def test_reset_contador_pos_cumprimento(self):
        """Após o encerramento do ciclo de suspensão, o contador de faltas ativas reseta a 0."""
        hoje = timezone.localdate()
        # Simular punição cumprida no passado
        punicao_passada = Punicao.objects.create(
            perfil=self.perfil,
            data_inicio=hoje - timedelta(days=20),
            data_fim=hoje - timedelta(days=5),
        )
        # Falta associada àquele ciclo passado
        Falta.objects.create(
            perfil=self.perfil,
            trecho='ida',
            data_falta=hoje - timedelta(days=15),
            data_expiracao=hoje + timedelta(days=15),
            consumida_por_punicao=False,
        )

        # get_faltas_ativas deve auto-consumir a falta do ciclo já cumprido
        ativas = PunishmentEngine.get_faltas_ativas(self.perfil)
        self.assertEqual(ativas.count(), 0)

        # Nova falta futura registrada após o fim da punição inicia contagem limpa em 1
        PunishmentEngine.registrar_falta(self.perfil, 'ida')
        novas_ativas = PunishmentEngine.get_faltas_ativas(self.perfil)
        self.assertEqual(novas_ativas.count(), 1)
