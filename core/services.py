from django.utils import timezone
from django.db import transaction
from datetime import timedelta, datetime, time as dt_time
from .models import ConfiguracaoOnibus, Inscricao


class TimeWindowEngine:
    """Avalia janela de inscrição — server-authoritative."""

    @classmethod
    def is_open(cls, config=None) -> bool:
        if config is None:
            config = ConfiguracaoOnibus.load()
        if not config:
            return False

        # Modo férias tem prioridade máxima
        if config.modo_ferias:
            return False

        # Override manual tem prioridade absoluta
        if config.override_janela == 'aberto':
            return True
        if config.override_janela == 'fechado':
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
    def next_opening(cls, config=None):
        if config is None:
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
    def seconds_until_next(cls, config=None):
        nxt = cls.next_opening(config=config)
        if not nxt:
            return None
        diff = nxt - timezone.localtime()
        return max(0, int(diff.total_seconds()))

    @classmethod
    def next_opening_timestamp(cls, config=None):
        """Retorna epoch (segundos) da próxima abertura — usado pelo countdown JS."""
        nxt = cls.next_opening(config=config)
        if not nxt:
            return None
        return int(nxt.timestamp())


class ManagementWindowEngine:
    """
    Avalia se o aluno pode gerenciar/cancelar sua inscrição.
    
    O botão fica disponível SEMPRE, EXCETO durante o blackout de cada trecho:
    [dia_viagem + horário_viagem - minutos_antes, dia_viagem + horário_viagem + minutos_apos]
    
    Como IDA e VOLTA podem ser em dias diferentes (ex: ida sexta 22h, volta domingo 17h),
    o blackout é calculado para o próximo ou atual dia da viagem na semana.
    """

    @classmethod
    def can_manage_ida(cls, config=None) -> bool:
        if config is None:
            config = ConfiguracaoOnibus.load()
        if not config:
            return False
        return cls._is_outside_blackout(
            config.dia_viagem_ida,
            config.horario_ida,
            config.minutos_fechar_antes_ida,
            config.minutos_reabrir_apos_ida,
        )

    @classmethod
    def can_manage_volta(cls, config=None) -> bool:
        if config is None:
            config = ConfiguracaoOnibus.load()
        if not config:
            return False
        return cls._is_outside_blackout(
            config.dia_viagem_volta,
            config.horario_volta,
            config.minutos_fechar_antes_volta,
            config.minutos_reabrir_apos_volta,
        )

    @classmethod
    def can_manage(cls) -> bool:
        """Retorna True se pelo menos um trecho pode ser gerenciado."""
        return cls.can_manage_ida() or cls.can_manage_volta()

    @classmethod
    def _is_outside_blackout(cls, dia_viagem, horario_viagem, minutos_antes, minutos_apos) -> bool:
        """
        Verifica se agora está FORA do blackout semanal.
        Calcula a viagem mais próxima (esta semana ou próxima) e checa.
        """
        now = timezone.localtime()
        current_weekday = now.isoweekday()

        # Dias até o dia da viagem (pode ser 0 se é hoje)
        days_until = (dia_viagem - current_weekday) % 7

        # Data da viagem esta semana
        viagem_date = now.date() + timedelta(days=days_until)
        viagem_dt = datetime.combine(viagem_date, horario_viagem)
        viagem_dt = timezone.make_aware(viagem_dt, timezone.get_current_timezone())

        blackout_start = viagem_dt - timedelta(minutes=minutos_antes)
        blackout_end = viagem_dt + timedelta(minutes=minutos_apos)

        # Checa blackout desta semana
        if blackout_start <= now <= blackout_end:
            return False

        # Também checar a viagem da semana passada (caso o blackout_end ainda não passou)
        viagem_dt_prev = viagem_dt - timedelta(days=7)
        blackout_end_prev = viagem_dt_prev + timedelta(minutes=minutos_apos)
        if viagem_dt_prev - timedelta(minutes=minutos_antes) <= now <= blackout_end_prev:
            return False

        return True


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
        field_status = f'status_{trecho}'

        # Blindagem: se o aluno estiver punido, status fica cancelado
        from attendance.services import PunishmentEngine
        if PunishmentEngine.is_punido(inscricao.perfil):
            setattr(inscricao, field_status, 'cancelado')
            inscricao.save(update_fields=[field_status])
            return

        # Lock confirmados para contagem precisa (previne overbooking)
        confirmed = Inscricao.objects.select_for_update().filter(
            **{field_status: 'confirmado'}
        ).count()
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

        from attendance.services import PunishmentEngine
        candidates = (
            Inscricao.objects.select_for_update()
            .filter(**{field_status: 'lista_espera'})
            .order_by(field_ordem, 'id')
        )
        next_in_line = None
        for candidate in candidates:
            if PunishmentEngine.is_punido(candidate.perfil):
                setattr(candidate, field_status, 'cancelado')
                candidate.save(update_fields=[field_status])
                continue
            next_in_line = candidate
            break

        if next_in_line:
            setattr(next_in_line, field_status, 'confirmado')
            next_in_line.promovido_em = timezone.now()
            next_in_line.save(update_fields=[field_status, 'promovido_em'])
            # Gamificação: promovido da fila
            from accounts.gamification import check_promotion
            check_promotion(next_in_line.perfil)
            # Push notification
            from accounts.push import send_push_to_perfil
            send_push_to_perfil(
                next_in_line.perfil,
                'Vaga confirmada!',
                f'Você saiu da lista de espera e agora está confirmado para {trecho.upper()}.'
            )
            # Email notification
            try:
                from accounts.services import send_html_email
                from django.conf import settings as django_settings
                send_html_email(
                    subject='Nimbus — Vaga confirmada!',
                    template_name='emails/queue_promotion.html',
                    context={
                        'trecho': trecho,
                        'dashboard_url': django_settings.SITE_URL + '/',
                        'nome': next_in_line.perfil.nome_completo or '',
                    },
                    recipient_list=[next_in_line.perfil.user.email],
                    plain_text=f'Parabéns! Você saiu da lista de espera e agora está confirmado para {trecho.upper()}. Acesse o Nimbus para mais detalhes.',
                )
            except Exception:
                pass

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
            # Notify demoted student
            try:
                from accounts.services import send_html_email
                from django.conf import settings as django_settings
                send_html_email(
                    subject='Nimbus — Alteração na sua vaga',
                    template_name='emails/queue_demotion.html',
                    context={
                        'trecho': trecho,
                        'nome': insc.perfil.nome_completo or '',
                        'dashboard_url': django_settings.SITE_URL + '/',
                    },
                    recipient_list=[insc.perfil.user.email],
                    plain_text=f'Houve uma redução de capacidade e sua vaga de {trecho.upper()} foi movida para lista de espera. Acesse o Nimbus para mais detalhes.',
                )
            except Exception:
                pass
