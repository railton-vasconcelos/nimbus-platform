from django.utils import timezone
from django.db import transaction
from datetime import timedelta
from .models import ConfiguracaoOnibus, Inscricao


class TimeWindowEngine:
    """Avalia janela de inscrição — server-authoritative."""

    @classmethod
    def is_open(cls) -> bool:
        config = ConfiguracaoOnibus.load()
        if not config:
            return False

        now = timezone.localtime()
        current_weekday = now.isoweekday()
        current_time = now.time()

        open_day = config.dia_abertura
        open_time = config.hora_abertura
        close_day = config.dia_fechamento
        close_time = config.hora_fechamento

        # Caso normal
        if (open_day, open_time) < (close_day, close_time):
            after_open = (current_weekday > open_day) or (current_weekday == open_day and current_time >= open_time)
            before_close = (current_weekday < close_day) or (current_weekday == close_day and current_time < close_time)
            return after_open and before_close
        # Caso wrap-around (ex: dom 18h → seg 12h)
        else:
            after_open = (current_weekday > open_day) or (current_weekday == open_day and current_time >= open_time)
            before_close = (current_weekday < close_day) or (current_weekday == close_day and current_time < close_time)
            return after_open or before_close

    @classmethod
    def next_opening(cls):
        config = ConfiguracaoOnibus.load()
        if not config:
            return None

        now = timezone.localtime()
        current_weekday = now.isoweekday()
        days_until_open = (config.dia_abertura - current_weekday) % 7

        if days_until_open == 0 and now.time() >= config.hora_abertura:
            days_until_open = 7

        next_open = now.replace(
            hour=config.hora_abertura.hour,
            minute=config.hora_abertura.minute,
            second=0, microsecond=0
        ) + timedelta(days=days_until_open)

        return next_open

    @classmethod
    def seconds_until_next(cls):
        nxt = cls.next_opening()
        if not nxt:
            return None
        diff = nxt - timezone.localtime()
        return max(0, int(diff.total_seconds()))


class QueueService:
    """Gerencia fila de espera e promoção automática."""

    @classmethod
    def get_confirmed_count(cls, trecho: str) -> int:
        return Inscricao.objects.filter(**{f'status_{trecho}': 'confirmado'}).count()

    @classmethod
    def get_wait_position(cls, inscricao, trecho: str) -> int:
        field_status = f'status_{trecho}'
        field_ordem = f'ordem_chegada_{trecho}'
        ordem = getattr(inscricao, field_ordem)
        if not ordem:
            return 0
        return Inscricao.objects.filter(
            **{field_status: 'lista_espera', f'{field_ordem}__lt': ordem}
        ).count() + 1

    @classmethod
    @transaction.atomic
    def assign_status(cls, inscricao, trecho: str):
        config = ConfiguracaoOnibus.load()
        if not config:
            return
        confirmed = cls.get_confirmed_count(trecho)
        field_status = f'status_{trecho}'
        if confirmed < config.capacidade:
            setattr(inscricao, field_status, 'confirmado')
        else:
            setattr(inscricao, field_status, 'lista_espera')
        inscricao.save(update_fields=[field_status])

    @classmethod
    @transaction.atomic
    def promote_next(cls, trecho: str):
        config = ConfiguracaoOnibus.load()
        if not config:
            return
        confirmed = cls.get_confirmed_count(trecho)
        if confirmed >= config.capacidade:
            return
        field_status = f'status_{trecho}'
        field_ordem = f'ordem_chegada_{trecho}'
        next_in_line = (
            Inscricao.objects.select_for_update()
            .filter(**{field_status: 'lista_espera'})
            .order_by(field_ordem, 'id')
            .first()
        )
        if next_in_line:
            setattr(next_in_line, field_status, 'confirmado')
            next_in_line.save(update_fields=[field_status])

    @classmethod
    @transaction.atomic
    def demote_excess(cls, trecho: str):
        config = ConfiguracaoOnibus.load()
        if not config:
            return
        field_status = f'status_{trecho}'
        field_ordem = f'ordem_chegada_{trecho}'
        confirmed = (
            Inscricao.objects.select_for_update()
            .filter(**{field_status: 'confirmado'})
            .order_by(field_ordem, 'id')
        )
        excess = confirmed.count() - config.capacidade
        if excess <= 0:
            return
        to_demote = list(confirmed.order_by(f'-{field_ordem}', '-id')[:excess])
        for insc in to_demote:
            setattr(insc, field_status, 'lista_espera')
            insc.save(update_fields=[field_status])
