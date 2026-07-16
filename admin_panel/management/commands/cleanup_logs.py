"""Limpa ActivityLogs com mais de 3 semanas."""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta

from admin_panel.models import ActivityLog


class Command(BaseCommand):
    help = 'Remove logs de atividade com mais de 3 semanas'

    def handle(self, *args, **options):
        cutoff = timezone.now() - timedelta(weeks=3)
        count, _ = ActivityLog.objects.filter(timestamp__lt=cutoff).delete()
        self.stdout.write(f'Removidos {count} logs antigos (antes de {cutoff.date()})')
