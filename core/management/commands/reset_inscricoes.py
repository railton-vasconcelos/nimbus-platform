"""
Management command para resetar (zerar) todas as inscrições e chamadas.
Executado via cron/scheduler a cada minuto, verifica se é hora de resetar
baseado na configuração (antes_abertura ou horario_fixo).
"""
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone

from attendance.models import Chamada
from core.models import ConfiguracaoOnibus, Inscricao


class Command(BaseCommand):
    help = 'Verifica se é hora de resetar as inscrições e executa o reset.'

    def handle(self, *args, **options):
        config = ConfiguracaoOnibus.load()
        if not config:
            self.stdout.write('Sem configuração. Nada a fazer.')
            return

        now = timezone.localtime()
        should_reset = False

        if config.reset_mode == 'antes_abertura':
            # Calcula quando a próxima abertura seria
            current_weekday = now.isoweekday()
            days_until = (config.dia_abertura - current_weekday) % 7
            if days_until == 0 and now.time() >= config.hora_abertura:
                days_until = 7

            abertura_dt = now.replace(
                hour=config.hora_abertura.hour,
                minute=config.hora_abertura.minute,
                second=0, microsecond=0
            ) + timedelta(days=days_until)

            reset_dt = abertura_dt - timedelta(minutes=config.reset_minutos_antes_abertura)

            # Verifica se estamos no minuto do reset (janela de 1 minuto)
            diff = (now - reset_dt).total_seconds()
            if 0 <= diff < 60:
                should_reset = True

        elif config.reset_mode == 'horario_fixo':
            if config.reset_dia and config.reset_hora:
                if (now.isoweekday() == config.reset_dia
                        and now.hour == config.reset_hora.hour
                        and now.minute == config.reset_hora.minute):
                    should_reset = True

        if should_reset:
            count = Inscricao.objects.count()
            Inscricao.objects.all().delete()

            # ╔══════════════════════════════════════════════════════════════╗
            # ║  IMPORTANTE: NUNCA deletar Chamada com consolidada=True!    ║
            # ║  Esses registros são o HISTÓRICO de viagens do aluno.       ║
            # ║  Perdê-los = perder conquistas, streaks e histórico.        ║
            # ╚══════════════════════════════════════════════════════════════╝
            chamada_count = Chamada.objects.filter(consolidada=False).count()
            Chamada.objects.filter(consolidada=False).delete()

            self.stdout.write(self.style.SUCCESS(
                f'Reset executado! {count} inscrições e {chamada_count} chamadas não-consolidadas removidas. '
                f'({Chamada.objects.filter(consolidada=True).count()} registros de histórico preservados)'
            ))
        else:
            self.stdout.write('Não é hora de resetar.')
