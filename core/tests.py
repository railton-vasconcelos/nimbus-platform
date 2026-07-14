from datetime import datetime, time
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone

from core.models import ConfiguracaoOnibus
from core.services import TimeWindowEngine


def _make_aware(dt):
    """Helper to make a naive datetime timezone-aware using the project timezone."""
    import zoneinfo
    tz = zoneinfo.ZoneInfo("America/Fortaleza")
    return dt.replace(tzinfo=tz)


class TimeWindowEngineSameDayTest(TestCase):
    """
    Testa janela que abre e fecha no mesmo dia da semana.
    Exemplo: Segunda 08:00 → Segunda 18:00
    """

    def setUp(self):
        ConfiguracaoOnibus.objects.create(
            pk=1,
            capacidade=40,
            horario_ida=time(7, 0),
            horario_volta=time(17, 0),
            dia_abertura=1,       # Segunda-feira
            hora_abertura=time(8, 0),
            dia_fechamento=1,     # Segunda-feira
            hora_fechamento=time(18, 0),
        )

    @patch('django.utils.timezone.localtime')
    def test_is_open_during_window(self, mock_localtime):
        """Dentro da janela (segunda 12:00) deve retornar True."""
        # Segunda-feira 12:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 6, 12, 0))
        self.assertTrue(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_open_at_opening_time(self, mock_localtime):
        """Exatamente na hora de abertura deve retornar True."""
        # Segunda-feira 08:00 exato
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 6, 8, 0))
        self.assertTrue(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_closed_at_closing_time(self, mock_localtime):
        """Exatamente na hora de fechamento deve retornar False (usa <, não <=)."""
        # Segunda-feira 18:00 exato
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 6, 18, 0))
        self.assertFalse(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_closed_before_opening(self, mock_localtime):
        """Antes da abertura no mesmo dia deve retornar False."""
        # Segunda-feira 07:59
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 6, 7, 59))
        self.assertFalse(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_closed_after_closing(self, mock_localtime):
        """Depois do fechamento no mesmo dia deve retornar False."""
        # Segunda-feira 18:01
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 6, 18, 1))
        self.assertFalse(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_closed_different_day(self, mock_localtime):
        """Em outro dia da semana deve retornar False."""
        # Terça-feira 12:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 7, 12, 0))
        self.assertFalse(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_next_opening_from_before_window(self, mock_localtime):
        """Antes da janela na mesma segunda, próxima abertura é no mesmo dia."""
        # Segunda-feira 06:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 6, 6, 0))
        result = TimeWindowEngine.next_opening()
        self.assertEqual(result.isoweekday(), 1)  # Segunda
        self.assertEqual(result.hour, 8)
        self.assertEqual(result.minute, 0)
        self.assertEqual(result.date(), datetime(2025, 1, 6).date())

    @patch('django.utils.timezone.localtime')
    def test_next_opening_from_after_window(self, mock_localtime):
        """Depois da janela na segunda, próxima abertura é na próxima segunda."""
        # Segunda-feira 19:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 6, 19, 0))
        result = TimeWindowEngine.next_opening()
        self.assertEqual(result.isoweekday(), 1)  # Segunda
        self.assertEqual(result.hour, 8)
        self.assertEqual(result.date(), datetime(2025, 1, 13).date())

    @patch('django.utils.timezone.localtime')
    def test_next_opening_from_different_day(self, mock_localtime):
        """De quarta, próxima abertura deve ser na próxima segunda."""
        # Quarta-feira 10:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 8, 10, 0))
        result = TimeWindowEngine.next_opening()
        self.assertEqual(result.isoweekday(), 1)
        self.assertEqual(result.date(), datetime(2025, 1, 13).date())


class TimeWindowEngineCrossDayTest(TestCase):
    """
    Testa janela que abre em um dia e fecha em outro (sem wrap-around de semana).
    Exemplo: Segunda 08:00 → Quarta 18:00
    """

    def setUp(self):
        ConfiguracaoOnibus.objects.create(
            pk=1,
            capacidade=40,
            horario_ida=time(7, 0),
            horario_volta=time(17, 0),
            dia_abertura=1,       # Segunda-feira
            hora_abertura=time(8, 0),
            dia_fechamento=3,     # Quarta-feira
            hora_fechamento=time(18, 0),
        )

    @patch('django.utils.timezone.localtime')
    def test_is_open_on_opening_day(self, mock_localtime):
        """No dia de abertura, após hora de abertura, deve estar aberta."""
        # Segunda 10:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 6, 10, 0))
        self.assertTrue(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_open_in_middle_day(self, mock_localtime):
        """No dia do meio (terça), deve estar aberta."""
        # Terça 14:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 7, 14, 0))
        self.assertTrue(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_open_on_closing_day_before_close(self, mock_localtime):
        """No dia de fechamento, antes da hora de fechar, deve estar aberta."""
        # Quarta 12:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 8, 12, 0))
        self.assertTrue(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_closed_on_closing_day_after_close(self, mock_localtime):
        """No dia de fechamento, após a hora de fechar, deve estar fechada."""
        # Quarta 18:30
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 8, 18, 30))
        self.assertFalse(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_closed_before_opening_day(self, mock_localtime):
        """Antes do dia de abertura (domingo), deve estar fechada."""
        # Domingo 12:00 (isoweekday=7, que é > dia_fechamento=3)
        # Neste caso normal, domingo está fora da janela seg-qua
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 5, 12, 0))
        self.assertFalse(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_closed_after_closing_day(self, mock_localtime):
        """Depois do dia de fechamento (quinta), deve estar fechada."""
        # Quinta 10:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 9, 10, 0))
        self.assertFalse(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_open_at_exact_opening(self, mock_localtime):
        """Exatamente na hora de abertura do dia de abertura."""
        # Segunda 08:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 6, 8, 0))
        self.assertTrue(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_closed_at_exact_closing(self, mock_localtime):
        """Exatamente na hora de fechamento do dia de fechamento."""
        # Quarta 18:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 8, 18, 0))
        self.assertFalse(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_next_opening_from_thursday(self, mock_localtime):
        """De quinta, a próxima abertura é na próxima segunda."""
        # Quinta 10:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 9, 10, 0))
        result = TimeWindowEngine.next_opening()
        self.assertEqual(result.isoweekday(), 1)
        self.assertEqual(result.date(), datetime(2025, 1, 13).date())
        self.assertEqual(result.hour, 8)


class TimeWindowEngineCrossWeekTest(TestCase):
    """
    Testa janela que cruza a fronteira da semana (wrap-around).
    Exemplo: Domingo 18:00 → Segunda 12:00
    (dia_abertura=7 > dia_fechamento=1, logo entra na lógica wrap-around)
    """

    def setUp(self):
        ConfiguracaoOnibus.objects.create(
            pk=1,
            capacidade=40,
            horario_ida=time(7, 0),
            horario_volta=time(17, 0),
            dia_abertura=7,       # Domingo
            hora_abertura=time(18, 0),
            dia_fechamento=1,     # Segunda-feira
            hora_fechamento=time(12, 0),
        )

    @patch('django.utils.timezone.localtime')
    def test_is_open_on_sunday_after_opening(self, mock_localtime):
        """Domingo 20:00 — dentro da janela (após abertura domingo)."""
        # Domingo 20:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 5, 20, 0))
        self.assertTrue(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_open_on_monday_before_closing(self, mock_localtime):
        """Segunda 10:00 — dentro da janela (antes do fechamento segunda)."""
        # Segunda 10:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 6, 10, 0))
        self.assertTrue(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_closed_on_monday_after_closing(self, mock_localtime):
        """Segunda 13:00 — fora da janela (após fechamento segunda)."""
        # Segunda 13:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 6, 13, 0))
        self.assertFalse(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_closed_on_sunday_before_opening(self, mock_localtime):
        """Domingo 16:00 — fora da janela (antes da abertura domingo)."""
        # Domingo 16:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 5, 16, 0))
        self.assertFalse(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_closed_mid_week(self, mock_localtime):
        """Quarta 12:00 — completamente fora da janela."""
        # Quarta 12:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 8, 12, 0))
        self.assertFalse(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_open_at_exact_opening(self, mock_localtime):
        """Exatamente no momento de abertura (domingo 18:00)."""
        # Domingo 18:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 5, 18, 0))
        self.assertTrue(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_closed_at_exact_closing(self, mock_localtime):
        """Exatamente no momento de fechamento (segunda 12:00)."""
        # Segunda 12:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 6, 12, 0))
        self.assertFalse(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_next_opening_from_monday_afternoon(self, mock_localtime):
        """De segunda à tarde, próxima abertura é no domingo seguinte."""
        # Segunda 14:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 6, 14, 0))
        result = TimeWindowEngine.next_opening()
        self.assertEqual(result.isoweekday(), 7)  # Domingo
        self.assertEqual(result.hour, 18)
        self.assertEqual(result.date(), datetime(2025, 1, 12).date())

    @patch('django.utils.timezone.localtime')
    def test_next_opening_from_wednesday(self, mock_localtime):
        """De quarta, próxima abertura é no domingo."""
        # Quarta 10:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 8, 10, 0))
        result = TimeWindowEngine.next_opening()
        self.assertEqual(result.isoweekday(), 7)  # Domingo
        self.assertEqual(result.hour, 18)
        self.assertEqual(result.date(), datetime(2025, 1, 12).date())


class TimeWindowEngineCrossWeekFridayToMondayTest(TestCase):
    """
    Testa outra variação de wrap-around: Sexta 20:00 → Segunda 08:00.
    A janela cobre sexta à noite, sábado, domingo e segunda de manhã.
    """

    def setUp(self):
        ConfiguracaoOnibus.objects.create(
            pk=1,
            capacidade=40,
            horario_ida=time(7, 0),
            horario_volta=time(17, 0),
            dia_abertura=5,       # Sexta-feira
            hora_abertura=time(20, 0),
            dia_fechamento=1,     # Segunda-feira
            hora_fechamento=time(8, 0),
        )

    @patch('django.utils.timezone.localtime')
    def test_is_open_friday_night(self, mock_localtime):
        """Sexta 22:00 — dentro da janela."""
        # Sexta 22:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 10, 22, 0))
        self.assertTrue(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_open_saturday(self, mock_localtime):
        """Sábado 14:00 — dentro da janela (dia inteiro entre abertura e fechamento)."""
        # Sábado 14:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 11, 14, 0))
        self.assertTrue(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_open_sunday(self, mock_localtime):
        """Domingo 10:00 — dentro da janela."""
        # Domingo 10:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 12, 10, 0))
        self.assertTrue(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_open_monday_early(self, mock_localtime):
        """Segunda 07:00 — dentro da janela (antes do fechamento)."""
        # Segunda 07:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 6, 7, 0))
        self.assertTrue(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_closed_monday_after_close(self, mock_localtime):
        """Segunda 09:00 — fora da janela (após fechamento)."""
        # Segunda 09:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 6, 9, 0))
        self.assertFalse(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_closed_wednesday(self, mock_localtime):
        """Quarta 12:00 — fora da janela."""
        # Quarta 12:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 8, 12, 0))
        self.assertFalse(TimeWindowEngine.is_open())

    @patch('django.utils.timezone.localtime')
    def test_is_closed_friday_before_opening(self, mock_localtime):
        """Sexta 18:00 — fora da janela (antes da abertura)."""
        # Sexta 18:00
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 10, 18, 0))
        self.assertFalse(TimeWindowEngine.is_open())


class TimeWindowEngineNoConfigTest(TestCase):
    """Testa comportamento quando não há configuração no banco."""

    def test_is_open_no_config(self):
        """Sem configuração, is_open() retorna False."""
        self.assertFalse(TimeWindowEngine.is_open())

    def test_next_opening_no_config(self):
        """Sem configuração, next_opening() retorna None."""
        self.assertIsNone(TimeWindowEngine.next_opening())

    def test_seconds_until_next_no_config(self):
        """Sem configuração, seconds_until_next() retorna None."""
        self.assertIsNone(TimeWindowEngine.seconds_until_next())


class TimeWindowEngineSecondsUntilNextTest(TestCase):
    """Testa seconds_until_next() retorna valor coerente."""

    def setUp(self):
        ConfiguracaoOnibus.objects.create(
            pk=1,
            capacidade=40,
            horario_ida=time(7, 0),
            horario_volta=time(17, 0),
            dia_abertura=1,       # Segunda-feira
            hora_abertura=time(8, 0),
            dia_fechamento=1,
            hora_fechamento=time(18, 0),
        )

    @patch('django.utils.timezone.localtime')
    def test_seconds_until_next_same_day(self, mock_localtime):
        """2 horas antes da abertura deve retornar ~7200 segundos."""
        # Segunda 06:00 (2h antes das 08:00)
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 6, 6, 0))
        seconds = TimeWindowEngine.seconds_until_next()
        self.assertEqual(seconds, 7200)

    @patch('django.utils.timezone.localtime')
    def test_seconds_until_next_is_non_negative(self, mock_localtime):
        """seconds_until_next() nunca retorna valor negativo."""
        # Segunda 08:30 (já passou da abertura, próxima é semana que vem)
        mock_localtime.return_value = _make_aware(datetime(2025, 1, 6, 8, 30))
        seconds = TimeWindowEngine.seconds_until_next()
        self.assertGreaterEqual(seconds, 0)
