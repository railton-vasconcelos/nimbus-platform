"""Exclui permanentemente contas com exclusão solicitada há mais de 30 dias."""

import os
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.conf import settings
from datetime import timedelta

from accounts.models import Perfil
from core.models import Inscricao


class Command(BaseCommand):
    help = 'Exclui contas com exclusão pendente há mais de 30 dias'

    def handle(self, *args, **options):
        cutoff = timezone.now() - timedelta(days=30)
        pendentes = Perfil.objects.filter(
            exclusao_solicitada_em__isnull=False,
            exclusao_solicitada_em__lte=cutoff,
        )

        count = 0
        for perfil in pendentes:
            nome = perfil.nome_completo
            email = perfil.user.email

            # Delete files
            if perfil.rg_url:
                filepath = settings.UPLOAD_DIR / perfil.rg_url
                if os.path.isfile(filepath):
                    os.remove(filepath)
            if perfil.matricula_url:
                filepath = settings.UPLOAD_DIR / perfil.matricula_url
                if os.path.isfile(filepath):
                    os.remove(filepath)

            Inscricao.objects.filter(perfil=perfil).delete()
            perfil.user.delete()
            count += 1
            self.stdout.write(f'  Deletado: {nome} ({email})')

        self.stdout.write(f'Total: {count} conta(s) excluída(s) permanentemente.')
