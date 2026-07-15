"""Management command para notificar quando a janela de inscrição abre.
Rode via cron a cada minuto. Só envia uma vez por abertura (usa cache)."""

from django.core.cache import cache
from django.core.management.base import BaseCommand

from accounts.push import send_push_to_all
from core.services import TimeWindowEngine


class Command(BaseCommand):
    help = "Envia push quando a janela abre (idempotente via cache)."

    def handle(self, *args, **options):
        if not TimeWindowEngine.is_open():
            # Limpa flag quando fecha (pra poder enviar de novo na próxima abertura)
            cache.delete('push_window_open_sent')
            return

        # Já enviou nesta abertura?
        if cache.get('push_window_open_sent'):
            return

        sent = send_push_to_all(
            'Inscrições abertas!',
            'O formulário de inscrição está aberto. Garanta sua vaga agora.'
        )

        # Marca como enviado (expira em 24h)
        cache.set('push_window_open_sent', True, 86400)
        self.stdout.write(self.style.SUCCESS(f'{sent} notificações enviadas.'))
