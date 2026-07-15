from django.utils import timezone
from django.db import transaction
from datetime import timedelta
from .models import Falta, Punicao


class PunishmentEngine:
    FALTAS_PARA_PUNICAO = 3
    DIAS_PUNICAO = 7
    DIAS_EXPIRACAO_FALTA = 30

    @classmethod
    def get_faltas_ativas(cls, perfil):
        today = timezone.localdate()
        return Falta.objects.filter(
            perfil=perfil, data_expiracao__gte=today,
            consumida_por_punicao=False, removida=False,
        )

    @classmethod
    def get_punicao_ativa(cls, perfil):
        today = timezone.localdate()
        return Punicao.objects.filter(perfil=perfil, data_fim__gte=today).first()

    @classmethod
    def is_punido(cls, perfil) -> bool:
        return cls.get_punicao_ativa(perfil) is not None

    @classmethod
    @transaction.atomic
    def registrar_falta(cls, perfil, trecho: str):
        today = timezone.localdate()
        falta = Falta.objects.create(
            perfil=perfil, trecho=trecho, data_falta=today,
            data_expiracao=today + timedelta(days=cls.DIAS_EXPIRACAO_FALTA),
        )
        faltas_ativas = cls.get_faltas_ativas(perfil)
        if faltas_ativas.count() >= cls.FALTAS_PARA_PUNICAO:
            cls._aplicar_punicao(perfil, faltas_ativas)
        return falta

    @classmethod
    def _aplicar_punicao(cls, perfil, faltas_ativas):
        today = timezone.localdate()
        Punicao.objects.create(
            perfil=perfil, data_inicio=today,
            data_fim=today + timedelta(days=cls.DIAS_PUNICAO),
        )
        faltas_ativas.update(consumida_por_punicao=True)

    @classmethod
    @transaction.atomic
    def recontar_punicao(cls, perfil):
        """
        Recalcula se a punição ativa ainda é válida após remoção de faltas.
        Se as faltas consumidas pela punição ficaram abaixo do threshold
        (porque foram removidas), revoga a punição.
        """
        punicao = cls.get_punicao_ativa(perfil)
        if not punicao:
            return

        # Contar quantas faltas consumidas por esta punição ainda estão ativas (não removidas)
        today = timezone.localdate()
        faltas_da_punicao = Falta.objects.filter(
            perfil=perfil,
            consumida_por_punicao=True,
            removida=False,
            data_expiracao__gte=today,
        ).count()

        # Se caiu abaixo do threshold, revogar punição
        if faltas_da_punicao < cls.FALTAS_PARA_PUNICAO:
            # Encerrar punição (setar data_fim para ontem)
            punicao.data_fim = today - timedelta(days=1)
            punicao.save(update_fields=['data_fim'])
            # Liberar faltas restantes para recontagem futura
            Falta.objects.filter(
                perfil=perfil,
                consumida_por_punicao=True,
                removida=False,
            ).update(consumida_por_punicao=False)
