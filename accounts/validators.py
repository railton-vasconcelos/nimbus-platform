import re
import os
import mimetypes

try:
    import magic
except (ImportError, Exception):
    magic = None

from django.core.exceptions import ValidationError


def _detect_mime(header: bytes, ext: str) -> str:
    """Detecta MIME type via python-magic ou fallback por assinaturas de bytes."""
    if magic is not None:
        try:
            return magic.from_buffer(header, mime=True)
        except Exception:
            pass

    # Fallback por assinaturas binárias (magic numbers)
    if header.startswith(b'%PDF'):
        return 'application/pdf'
    if header.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    if header.startswith(b'\xff\xd8\xff'):
        return 'image/jpeg'

    # Fallback por extensão
    mime_type, _ = mimetypes.guess_type(f'file{ext}')
    return mime_type or 'application/octet-stream'



def validate_cpf(value):
    """Valida CPF com algoritmo completo (módulo 11)."""
    digits = re.sub(r'[^0-9]', '', value)
    if len(digits) != 11:
        raise ValidationError('CPF deve conter exatamente 11 dígitos numéricos.')

    # Rejeita sequências com todos os dígitos iguais
    if len(set(digits)) == 1:
        raise ValidationError('CPF inválido.')

    # Calcula primeiro dígito verificador
    soma = sum(int(digits[i]) * (10 - i) for i in range(9))
    resto = soma % 11
    dv1 = 0 if resto < 2 else 11 - resto
    if int(digits[9]) != dv1:
        raise ValidationError('CPF inválido.')

    # Calcula segundo dígito verificador
    soma = sum(int(digits[i]) * (11 - i) for i in range(10))
    resto = soma % 11
    dv2 = 0 if resto < 2 else 11 - resto
    if int(digits[10]) != dv2:
        raise ValidationError('CPF inválido.')

    return digits


ALLOWED_MIMES = {'image/jpeg', 'image/png', 'application/pdf'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def validate_upload(file):
    """Valida upload: tamanho, extensão e magic bytes (tipo real do arquivo)."""
    if file.size > MAX_FILE_SIZE:
        raise ValidationError('Arquivo excede o tamanho máximo de 10MB.')

    # Verifica extensão
    ext = os.path.splitext(file.name)[1].lower()
    allowed_extensions = {'.jpg', '.jpeg', '.png', '.pdf'}
    if ext not in allowed_extensions:
        raise ValidationError(f'Formato não permitido ({ext}). Use JPG, PNG ou PDF.')

    # Verifica tipo real via magic bytes (não confia em content_type do cliente)
    header = file.read(2048)
    file.seek(0)
    real_mime = _detect_mime(header, ext)
    if real_mime not in ALLOWED_MIMES:
        raise ValidationError(
            f'O conteúdo real do arquivo ({real_mime}) não corresponde a um tipo permitido. '
            f'Use JPG, PNG ou PDF.'
        )



# =============================================================================
# Validador de senha customizado
# =============================================================================

class NoSequentialPasswordValidator:
    """
    Rejeita senhas com caracteres sequenciais (123456, abcdef, etc.)
    e senhas triviais como apenas dígitos consecutivos.
    """

    SEQUENTIAL_PATTERNS = [
        '012345', '123456', '234567', '345678', '456789',
        '567890', '098765', '987654', '876543', '765432',
        '654321', '543210',
        'abcdef', 'bcdefg', 'cdefgh', 'defghi', 'efghij',
        'qwerty', 'qweasd', 'asdfgh', 'zxcvbn',
        'fedcba',
    ]

    def validate(self, password, user=None):
        pw_lower = password.lower()

        # Checa padrões sequenciais conhecidos
        for pattern in self.SEQUENTIAL_PATTERNS:
            if pattern in pw_lower:
                raise ValidationError(
                    'A senha não pode conter sequências óbvias (ex: 123456, abcdef, qwerty).',
                    code='password_sequential',
                )

        # Checa se é uma sequência crescente ou decrescente de dígitos
        if password.isdigit() and len(password) >= 4:
            diffs = [int(password[i+1]) - int(password[i]) for i in range(len(password) - 1)]
            if len(set(diffs)) == 1 and diffs[0] in (1, -1):
                raise ValidationError(
                    'A senha não pode ser uma sequência numérica (ex: 1234, 9876).',
                    code='password_sequential_digits',
                )

    def get_help_text(self):
        return 'Sua senha não pode conter sequências óbvias como 123456, abcdef ou qwerty.'


def validate_upload_dynamic(file, tipo_documento):
    """Valida upload baseado no TipoDocumento (formato aceito, tamanho, magic bytes)."""
    if file.size > MAX_FILE_SIZE:
        raise ValidationError('Arquivo excede o tamanho máximo de 10MB.')

    # Verifica extensão baseada no formato aceito
    ext = os.path.splitext(file.name)[1].lower()
    if tipo_documento.formato_aceito == 'imagem':
        allowed_ext = {'.jpg', '.jpeg', '.png'}
    elif tipo_documento.formato_aceito == 'pdf':
        allowed_ext = {'.pdf'}
    else:
        allowed_ext = {'.jpg', '.jpeg', '.png', '.pdf'}

    if ext not in allowed_ext:
        raise ValidationError(f'Formato não permitido ({ext}). Aceitos: {", ".join(allowed_ext)}')

    # Verifica tipo real via magic bytes
    header = file.read(2048)
    file.seek(0)
    real_mime = _detect_mime(header, ext)
    if real_mime not in tipo_documento.mimes_aceitos:
        raise ValidationError(
            f'O conteúdo real do arquivo ({real_mime}) não corresponde ao formato aceito.'
        )

