from django.utils import timezone
from django.db import transaction
from datetime import timedelta
from .models import Falta, Punicao


class PunishmentEngine:
    FALTAS_PARA_PUNICAO = 3
    DIAS_EXPIRACAO_FALTA = 30

    @classmethod
    def get_limite_faltas(cls) -> int:
        """Obtém o limite de faltas configurado no sistema ou fallback para o padrão (3)."""
        try:
            from core.models import ConfiguracaoOnibus
            config = ConfiguracaoOnibus.load()
            if config and hasattr(config, 'limite_faltas') and config.limite_faltas:
                return config.limite_faltas
        except Exception:
            pass
        return cls.FALTAS_PARA_PUNICAO

    @classmethod
    def calcular_fim_punicao(cls, data_referencia=None):
        """
        Calcula o encerramento da punição pelo ciclo operacional semanal.
        Qualquer falta punitiva na Semana N (seja na Ida de Sexta ou na Volta de Domingo)
        bloqueia o passageiro para TODO o ciclo da Semana N+1 (Ida de Sexta e Volta de Domingo).
        O encerramento do bloqueio ocorre após o domingo da Semana N+1 (na virada da segunda-feira seguinte).
        """
        if data_referencia is None:
            data_referencia = timezone.localdate()
        # isoweekday: 1=segunda .. 7=domingo
        dias_ate_domingo = 7 - data_referencia.isoweekday()
        domingo_semana_n = data_referencia + timedelta(days=dias_ate_domingo)
        domingo_semana_n_plus_1 = domingo_semana_n + timedelta(days=7)
        return domingo_semana_n_plus_1

    @classmethod
    def get_faltas_ativas(cls, perfil):
        """
        Retorna faltas ativas não consumidas e dentro da validade.
        Garante o reset pós-cumprimento: faltas com data_falta anterior ou igual
        ao fim da última punição cumprida/em andamento são marcadas como consumidas.
        """
        today = timezone.localdate()

        ultima_punicao = Punicao.objects.filter(perfil=perfil).order_by('-data_fim').first()
        if ultima_punicao:
            Falta.objects.filter(
                perfil=perfil,
                data_falta__lte=ultima_punicao.data_fim,
                consumida_por_punicao=False,
            ).update(consumida_por_punicao=True)

        return Falta.objects.filter(
            perfil=perfil,
            data_expiracao__gte=today,
            consumida_por_punicao=False,
            removida=False,
        )

    @classmethod
    def get_punicao_ativa(cls, perfil):
        today = timezone.localdate()
        return Punicao.objects.filter(perfil=perfil, data_fim__gte=today).order_by('-data_fim').first()

    @classmethod
    def is_punido(cls, perfil) -> bool:
        return cls.get_punicao_ativa(perfil) is not None

    @classmethod
    @transaction.atomic
    def registrar_falta(cls, perfil, trecho: str):
        today = timezone.localdate()
        falta = Falta.objects.create(
            perfil=perfil,
            trecho=trecho,
            data_falta=today,
            data_expiracao=today + timedelta(days=cls.DIAS_EXPIRACAO_FALTA),
        )

        # Se o perfil já possui punição ativa que cobre a data de hoje, consome a falta
        punicao_ativa = cls.get_punicao_ativa(perfil)
        if punicao_ativa and falta.data_falta <= punicao_ativa.data_fim:
            falta.consumida_por_punicao = True
            falta.save(update_fields=['consumida_por_punicao'])
            return falta

        faltas_ativas = cls.get_faltas_ativas(perfil)
        limite = cls.get_limite_faltas()
        if faltas_ativas.count() >= limite:
            cls._aplicar_punicao(perfil, faltas_ativas)
        return falta

    @classmethod
    def _aplicar_punicao(cls, perfil, faltas_ativas):
        today = timezone.localdate()
        data_fim = cls.calcular_fim_punicao(today)
        punicao = Punicao.objects.create(
            perfil=perfil,
            data_inicio=today,
            data_fim=data_fim,
        )
        # Consome todas as faltas não consumidas registradas até a data da punição
        Falta.objects.filter(
            perfil=perfil,
            data_falta__lte=today,
            removida=False,
            consumida_por_punicao=False,
        ).update(consumida_por_punicao=True)
        return punicao

    @classmethod
    @transaction.atomic
    def recontar_punicao(cls, perfil):
        """
        Recalcula se a punição ativa ainda é válida após remoção de faltas.
        Se as faltas consumidas pela punição ficaram abaixo do threshold dinâmico
        (porque foram removidas/justificadas), revoga a punição.
        """
        punicao = cls.get_punicao_ativa(perfil)
        if not punicao:
            return

        today = timezone.localdate()
        faltas_desta_punicao = Falta.objects.filter(
            perfil=perfil,
            consumida_por_punicao=True,
            removida=False,
            data_expiracao__gte=today,
            created_at__lte=punicao.created_at,
        )

        limite = cls.get_limite_faltas()
        if faltas_desta_punicao.count() < limite:
            punicao.data_fim = today - timedelta(days=1)
            punicao.save(update_fields=['data_fim'])
            faltas_desta_punicao.update(consumida_por_punicao=False)
