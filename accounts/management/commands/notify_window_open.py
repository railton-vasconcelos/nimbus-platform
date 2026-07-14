"""Management command para notificar usuários quando a janela de inscrição abre."""

from django.core.management.base import BaseCommand

from accounts.models import Perfil
from accounts.push import send_push_notification
from core.services import TimeWindowEngine


class Command(BaseCommand):
    help = "Envia push notification para usuários aprovados quando a janela está aberta."

    def handle(self, *args, **options):
        if not TimeWindowEngine.is_open():
            self.stdout.write("Janela fechada. Nenhuma notificação enviada.")
            return

        # Busca perfis aprovados com push subscription configurada
        perfis = Perfil.objects.filter(
            status_analise=Perfil.StatusAnalise.APROVADO,
            push_subscription__isnull=False,
        )

        sent = 0
        failed = 0

        for perfil in perfis:
            success = send_push_notification(
                subscription_info=perfil.push_subscription,
                title="Janela Aberta!",
                body="Inscreva-se agora!",
            )
            if success:
                sent += 1
            else:
                failed += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Notificações enviadas: {sent} | Falhas: {failed}"
            )
        )
