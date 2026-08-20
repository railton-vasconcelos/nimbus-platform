"""Engine de gamificação — streaks e conquistas."""

from django.utils import timezone
from django.db import transaction
from datetime import timedelta, datetime

from .models import Perfil, Conquista, ConquistaAluno


def grant_achievement(perfil, criterio):
    """Concede conquista se ainda não tem."""
    conquista = Conquista.objects.filter(criterio=criterio).first()
    if not conquista:
        return False
    _, created = ConquistaAluno.objects.get_or_create(perfil=perfil, conquista=conquista)
    return created


def update_streak(perfil, presente):
    """
    Atualiza streak após consolidação da chamada.
    Incrementa no máximo 1x por semana (evita double-count quando ida e volta
    são consolidados separadamente).
    """
    from attendance.models import Chamada

    now = timezone.now()
    current_week = (now.isocalendar()[0], now.isocalendar()[1])

    if presente:
        ultima_consolidacao = (
            Chamada.objects.filter(perfil=perfil, presente=True, consolidada=True)
            .exclude(consolidada_em__isnull=True)
            .order_by('-consolidada_em')
            .first()
        )

        if ultima_consolidacao and ultima_consolidacao.consolidada_em:
            last_week = (
                ultima_consolidacao.consolidada_em.isocalendar()[0],
                ultima_consolidacao.consolidada_em.isocalendar()[1],
            )
            if last_week == current_week:
                return

        perfil.streak_atual += 1
        if perfil.streak_atual > perfil.maior_streak:
            perfil.maior_streak = perfil.streak_atual
    else:
        today = now.date()
        weekday_offset = today.weekday()
        week_start = today - timedelta(days=weekday_offset)
        week_end = week_start + timedelta(days=7)

        tem_presenca_esta_semana = (
            Chamada.objects.filter(
                perfil=perfil, presente=True, consolidada=True,
                consolidada_em__date__gte=week_start,
                consolidada_em__date__lt=week_end,
            ).exists()
        )
        if not tem_presenca_esta_semana:
            perfil.streak_atual = 0

    perfil.save(update_fields=['streak_atual', 'maior_streak'])


def check_achievements_after_chamada(perfil):
    """Verifica e concede conquistas baseadas no estado atual após consolidação."""
    from attendance.models import Chamada, Falta, Punicao
    from core.models import Inscricao, ConfiguracaoOnibus

    total_presencas = Chamada.objects.filter(perfil=perfil, presente=True, consolidada=True).count()
    total_faltas = Falta.objects.filter(perfil=perfil, removida=False).count()

    # === MILESTONES DE PRESENÇA ===

    if total_presencas >= 1:
        grant_achievement(perfil, 'primeira_viagem')
    if total_presencas >= 4:
        grant_achievement(perfil, 'primeiro_semestre')
    if total_presencas >= 10:
        grant_achievement(perfil, 'veterano')
    if total_presencas >= 50:
        grant_achievement(perfil, 'cinquenta_viagens')
    if total_presencas >= 100:
        grant_achievement(perfil, 'cem_viagens')

    # Invicto — 20 presenças sem falta
    if total_presencas >= 20 and total_faltas == 0:
        grant_achievement(perfil, 'invicto')

    # Semestre perfeito — 16+ presenças sem falta
    if total_presencas >= 16 and total_faltas == 0:
        grant_achievement(perfil, 'semestre_perfeito')

    # Mês de Ouro — streak >= 4 ainda no primeiro mês (até 8 presenças)
    if perfil.streak_atual >= 4 and total_presencas <= 8:
        grant_achievement(perfil, 'primeiro_mes_perfeito')

    # === STREAKS ===

    if perfil.streak_atual >= 3:
        grant_achievement(perfil, 'streak_3')
    if perfil.streak_atual >= 5:
        grant_achievement(perfil, 'streak_5')
    if perfil.streak_atual >= 10:
        grant_achievement(perfil, 'streak_10')
    if perfil.streak_atual >= 20:
        grant_achievement(perfil, 'streak_20')

    # === RESILIÊNCIA ===

    # Resiliente — perdeu streak e reconstruiu pra 3+
    if perfil.streak_atual >= 3 and perfil.maior_streak > perfil.streak_atual:
        grant_achievement(perfil, 'resiliente')

    # Sobrevivente — já foi punido e voltou com streak 3+
    if Punicao.objects.filter(perfil=perfil).exists() and perfil.streak_atual >= 3:
        grant_achievement(perfil, 'sobrevivente')

    # Ave Fênix — já levou falta mas tem streak >= 5 agora
    if total_faltas > 0 and perfil.streak_atual >= 5:
        grant_achievement(perfil, 'faltou_voltou')

    # === SOCIAIS / ENGAJAMENTO ===

    # Completo (ida e volta)
    insc = Inscricao.objects.filter(perfil=perfil).first()
    if insc and insc.status_ida == 'confirmado' and insc.status_volta == 'confirmado':
        if total_presencas >= 5:
            grant_achievement(perfil, 'ida_e_volta')

    # Lotação Máxima — viajou com ônibus 100% cheio
    config = ConfiguracaoOnibus.load()
    if config and config.capacidade:
        from admin_panel.models import ViagemSemanal
        viagens_lotadas = ViagemSemanal.objects.filter(
            total_confirmados__gte=config.capacidade
        )
        if viagens_lotadas.exists():
            datas_lotadas = list(viagens_lotadas.values_list('data', flat=True))
            presenca_em_lotado = Chamada.objects.filter(
                perfil=perfil, presente=True, consolidada=True,
                consolidada_em__date__in=datas_lotadas,
            ).exists()
            if presenca_em_lotado:
                grant_achievement(perfil, 'todo_mundo_junto')

    # Pioneiro — entre os primeiros 10 cadastrados
    primeiros_10_ids = list(
        Perfil.objects.order_by('created_at').values_list('pk', flat=True)[:10]
    )
    if perfil.pk in primeiros_10_ids:
        grant_achievement(perfil, 'pioneiro')

    # Formando — completou >= 16 semanas (um semestre inteiro)
    if perfil.maior_streak >= 16:
        grant_achievement(perfil, 'semestre_completo')

    # === RECORDISTA (secreta) ===
    maior_streak_geral = (
        Perfil.objects.order_by('-maior_streak')
        .values_list('maior_streak', flat=True)
        .first() or 0
    )
    if perfil.maior_streak >= maior_streak_geral and perfil.maior_streak >= 5:
        grant_achievement(perfil, 'maior_streak_sistema')

    # === COLECIONADOR (secreta) ===
    total_conquistas_sistema = Conquista.objects.exclude(criterio='todas_conquistas').count()
    total_obtidas = ConquistaAluno.objects.filter(perfil=perfil).exclude(
        conquista__criterio='todas_conquistas'
    ).count()
    if total_conquistas_sistema > 0 and total_obtidas >= total_conquistas_sistema:
        grant_achievement(perfil, 'todas_conquistas')


def check_early_bird(perfil, inscricao):
    """Checa se aluno se inscreveu nos primeiros 60 segundos da abertura da janela."""
    from core.models import ConfiguracaoOnibus

    config = ConfiguracaoOnibus.load()
    if not config:
        return

    ordem = inscricao.ordem_chegada_ida or inscricao.ordem_chegada_volta
    if not ordem:
        return

    # Calcular o horário exato de abertura DESTA semana
    now = timezone.localtime()
    current_weekday = now.isoweekday()
    days_since_open = (current_weekday - config.dia_abertura) % 7

    abertura_date = now.date() - timedelta(days=days_since_open)
    abertura_dt = datetime.combine(abertura_date, config.hora_abertura)
    abertura_dt = timezone.make_aware(abertura_dt, timezone.get_current_timezone())

    # Janela aberta via override — não tem horário de referência
    if config.override_janela == 'aberto':
        return

    # Madrugador — inscreveu nos primeiros 60 segundos
    diff = (ordem - abertura_dt).total_seconds()
    if 0 <= diff <= 60:
        grant_achievement(perfil, 'madrugador')

    # Relâmpago — madrugador 3x seguidas (checa se já tem 3 inscrições early)
    from attendance.models import Chamada
    # Contar semanas em que foi madrugador (ordem_chegada dentro de 60s da abertura)
    # Simplificação: se já tem conquista 'madrugador' e streak >= 3, concede
    if perfil.streak_atual >= 3:
        tem_madrugador = ConquistaAluno.objects.filter(
            perfil=perfil, conquista__criterio='madrugador'
        ).exists()
        if tem_madrugador:
            grant_achievement(perfil, 'madrugador_3x')


def check_inscription_timing(perfil, inscricao):
    """Checa conquistas relacionadas ao timing da inscrição."""
    from core.models import ConfiguracaoOnibus, Inscricao
    from core.services import TimeWindowEngine

    config = ConfiguracaoOnibus.load()
    if not config:
        return

    ordem = inscricao.ordem_chegada_ida or inscricao.ordem_chegada_volta
    if not ordem:
        return

    # Coruja — inscreveu entre meia-noite e 5h da manhã
    hora_inscricao = timezone.localtime(ordem).hour
    if 0 <= hora_inscricao < 5:
        grant_achievement(perfil, 'meia_noite')

    # Por um Fio — inscreveu faltando menos de 5 minutos pro fechamento
    now = timezone.localtime()
    current_weekday = now.isoweekday()
    days_until_close = (config.dia_fechamento - current_weekday) % 7
    fechamento_date = now.date() + timedelta(days=days_until_close)
    fechamento_dt = datetime.combine(fechamento_date, config.hora_fechamento)
    fechamento_dt = timezone.make_aware(fechamento_dt, timezone.get_current_timezone())

    tempo_ate_fechar = (fechamento_dt - timezone.localtime(ordem)).total_seconds()
    if 0 < tempo_ate_fechar <= 300:  # 5 minutos = 300 segundos
        grant_achievement(perfil, 'quase_perdeu')

    # Último a Bordo — pegou a última vaga (confirmados == capacidade após inscrição)
    if config.capacidade:
        confirmados_ida = Inscricao.objects.filter(status_ida='confirmado').count()
        confirmados_volta = Inscricao.objects.filter(status_volta='confirmado').count()
        if confirmados_ida == config.capacidade or confirmados_volta == config.capacidade:
            if inscricao.status_ida == 'confirmado' or inscricao.status_volta == 'confirmado':
                grant_achievement(perfil, 'ultima_vaga')


def check_promotion(perfil):
    """Concede conquista quando aluno é promovido da lista de espera."""
    grant_achievement(perfil, 'fila_promovido')


def check_cancelou_e_voltou(perfil):
    """Concede conquista quando aluno cancela e se inscreve de novo na mesma semana."""
    grant_achievement(perfil, 'cancelou_e_voltou')
