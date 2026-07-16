"""Serviços de I/O do módulo accounts (uploads, etc.)."""

import logging
import os
import uuid

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)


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


def send_html_email(subject, template_name, context, recipient_list, plain_text):
    """
    Renderiza template HTML e envia email com fallback plain-text.

    Retorna True se enviado com sucesso, False caso contrário.
    Nunca levanta exceção. Envio é feito em thread separada para não
    bloquear a resposta HTTP.
    """
    import threading

    def _send():
        try:
            html_content = render_to_string(template_name, context)
            send_mail(
                subject,
                plain_text,
                from_email=None,
                recipient_list=recipient_list,
                html_message=html_content,
            )
        except Exception as e:
            logger.error(
                'Falha ao enviar email "%s" (template=%s, destinatários=%s): %s',
                subject,
                template_name,
                recipient_list,
                e,
            )

    try:
        threading.Thread(target=_send, daemon=True).start()
        return True
    except Exception as e:
        logger.error('Falha ao iniciar thread de email: %s', e)
        return False
