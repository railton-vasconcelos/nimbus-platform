import re
import uuid
import os
from django.core.exceptions import ValidationError
from django.conf import settings


def validate_cpf(value):
    """Valida que o CPF tem exatamente 11 dígitos numéricos."""
    digits = re.sub(r'[^0-9]', '', value)
    if len(digits) != 11:
        raise ValidationError('CPF deve conter exatamente 11 dígitos numéricos.')
    # Verifica se não é sequência repetida (ex: 111.111.111-11)
    if len(set(digits)) == 1:
        raise ValidationError('CPF inválido.')
    return digits


ALLOWED_MIMES = {'image/jpeg', 'image/png', 'application/pdf'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def validate_upload(file):
    """Valida upload: tamanho e tipo de arquivo."""
    if file.size > MAX_FILE_SIZE:
        raise ValidationError('Arquivo excede o tamanho máximo de 10MB.')

    # Verifica extensão
    ext = os.path.splitext(file.name)[1].lower()
    allowed_extensions = {'.jpg', '.jpeg', '.png', '.pdf'}
    if ext not in allowed_extensions:
        raise ValidationError(f'Formato não permitido ({ext}). Use JPG, PNG ou PDF.')

    # Verifica content_type
    if file.content_type not in ALLOWED_MIMES:
        raise ValidationError(f'Tipo de arquivo inválido: {file.content_type}')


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
