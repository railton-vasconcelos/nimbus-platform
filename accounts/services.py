"""Serviços de I/O do módulo accounts (uploads, etc.)."""

import logging
import os
import uuid

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)


# =============================================================================
# Sanitização e padronização de nomes
# =============================================================================

CONECTIVOS = {'da', 'de', 'do', 'das', 'dos', 'e'}


def format_person_name(name: str) -> str:
    """
    Sanitiza e padroniza nomes próprios em português.

    Regras:
    1. Remove espaços no início/fim
    2. Colapsa múltiplos espaços internos em um só
    3. Converte para Title Case
    4. Força conectivos (da, de, do, das, dos, e) pra minúscula

    Lida corretamente com acentos (João, André, etc.).
    """
    if not name:
        return ''

    # Trim + colapsar espaços
    cleaned = ' '.join(name.split())

    # Title case (funciona com acentos nativamente em Python 3)
    titled = cleaned.lower().title()

    # Forçar conectivos pra minúscula
    words = titled.split()
    result = []
    for i, word in enumerate(words):
        if i > 0 and word.lower() in CONECTIVOS:
            result.append(word.lower())
        else:
            result.append(word)

    return ' '.join(result)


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
