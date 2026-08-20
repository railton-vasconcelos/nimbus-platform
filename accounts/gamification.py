"""Engine de gamificação — streaks e conquistas."""

from django.utils import timezone
from django.db import transaction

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
    from datetime import timedelta

    now = timezone.now()
    current_week = (now.isocalendar()[0], now.isocalendar()[1])

    if presente:
        # Verificar se já incrementou nesta semana — checando se já existe
        # uma chamada consolidada (de outro trecho) nesta mesma semana ISO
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
                # Já contou esta semana — não incrementar novamente
                return

        perfil.streak_atual += 1
        if perfil.streak_atual > perfil.maior_streak:
            perfil.maior_streak = perfil.streak_atual
    else:
        # Só zera se NENHUMA presença nesta semana (pode ter ido na ida mas faltado na volta)
        # Verificar se há alguma presença consolidada nesta semana
        # Calculando range da semana ISO atual (seg-dom)
        today = now.date()
        weekday_offset = today.weekday()  # 0=seg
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
    """Verifica e concede conquistas baseadas no estado atual."""
    from attendance.models import Chamada, Falta, Punicao

    total_presencas = Chamada.objects.filter(perfil=perfil, presente=True, consolidada=True).count()
    total_faltas = Falta.objects.filter(perfil=perfil, removida=False).count()

    # Primeira viagem
    if total_presencas >= 1:
        grant_achievement(perfil, 'primeira_viagem')

    # Calouro — primeiro mês (4 presenças)
    if total_presencas >= 4:
        grant_achievement(perfil, 'primeiro_semestre')

    # Veterano — 10 presenças
    if total_presencas >= 10:
        grant_achievement(perfil, 'veterano')

    # Meio Centenário — 50 presenças
    if total_presencas >= 50:
        grant_achievement(perfil, 'cinquenta_viagens')

    # Invicto — 20 presenças sem falta
    if total_presencas >= 20 and total_faltas == 0:
        grant_achievement(perfil, 'invicto')

    # Semestre perfeito — 16+ presenças sem falta
    if total_presencas >= 16 and total_faltas == 0:
        grant_achievement(perfil, 'semestre_perfeito')

    # Streak achievements
    if perfil.streak_atual >= 3:
        grant_achievement(perfil, 'streak_3')
    if perfil.streak_atual >= 5:
        grant_achievement(perfil, 'streak_5')
    if perfil.streak_atual >= 10:
        grant_achievement(perfil, 'streak_10')

    # Resiliente — perdeu streak e reconstruiu pra 3+
    if perfil.streak_atual >= 3 and perfil.maior_streak > perfil.streak_atual:
        grant_achievement(perfil, 'resiliente')

    # Sobrevivente — já foi punido e voltou com streak 3+
    if Punicao.objects.filter(perfil=perfil).exists() and perfil.streak_atual >= 3:
        grant_achievement(perfil, 'sobrevivente')

    # Completo (ida e volta) — usa ambos os trechos
    from core.models import Inscricao
    insc = Inscricao.objects.filter(perfil=perfil).first()
    if insc and insc.status_ida == 'confirmado' and insc.status_volta == 'confirmado':
        if total_presencas >= 5:
            grant_achievement(perfil, 'ida_e_volta')


def check_early_bird(perfil, inscricao):
    """Checa se aluno se inscreveu nos primeiros 60 segundos da abertura da janela."""
    from core.services import TimeWindowEngine
    from core.models import ConfiguracaoOnibus
    from datetime import timedelta, datetime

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

    # Janela pode estar aberta via override — nesse caso não é possível calcular
    if config.override_janela == 'aberto':
        return

    # Verificar se a inscrição foi feita nos primeiros 60 segundos após a abertura
    diff = (ordem - abertura_dt).total_seconds()
    if 0 <= diff <= 60:
        grant_achievement(perfil, 'madrugador')
