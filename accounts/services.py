"""Serviços de I/O do módulo accounts (uploads, etc.)."""

import os
import uuid

from django.conf import settings


def save_upload(file):
    """Salva arquivo com nome UUID em UPLOAD_DIR. Retorna o filename."""
    ext = os.path.splitext(file.name)[1].lower()
    filename = f'{uuid.uuid4().hex}{ext}'
    filepath = os.path.join(settings.UPLOAD_DIR, filename)

    # Garante que o diretório existe
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    with open(filepath, 'wb+') as dest:
        for chunk in file.chunks():
            dest.write(chunk)

    return filename
