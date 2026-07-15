# Implementation Tasks — UX Improvements

## Task 1: Histórico de Viagens do Aluno
- [x] 1.1 Criar view `HistoricoViagensView` em `accounts/views.py`
- [x] 1.2 Criar template `accounts/historico.html`
- [x] 1.3 Adicionar URL `/conta/perfil/historico/`
- [x] 1.4 Adicionar link "Histórico de viagens" na tela de perfil
- [x] 1.5 Passar contexto com total de viagens realizadas

## Task 2: Aviso de Promoção na Lista de Espera
- [x] 2.1 Adicionar campo `promovido_em` no modelo `Inscricao`
- [x] 2.2 Alterar `QueueService.promote_next()` para setar `promovido_em`
- [x] 2.3 Alterar `DashboardView` para verificar promoção recente (24h)
- [x] 2.4 Adicionar banner no `status_panel.html`
- [x] 2.5 Criar migration
- [x] 2.6 Enviar push notification para o aluno promovido

## Task 3: Lembrete "Sua viagem é hoje"
- [x] 3.1 Alterar `DashboardView` para calcular se a viagem é hoje
- [x] 3.2 Passar flags `viagem_hoje_ida/volta` + horário no contexto
- [x] 3.3 Adicionar card de lembrete no `status_panel.html`
- [x] 3.4 Mostrar apenas se faltam menos de 12h para partida

## Task 4: Exportar Lista como HTML Imprimível
- [x] 4.1 Criar template `admin_panel/lista_print.html` com layout clean para impressão
- [x] 4.2 Alterar `ExportarListaPDFView` para aceitar `?formato=print`
- [x] 4.3 Template com botão "Imprimir" e `@media print`

## Task 5: Alerta de Ônibus Quase Cheio (90%)
- [x] 5.1 Calcular porcentagem de ocupação no DashboardView (admin)
- [x] 5.2 Passar flags `alerta_lotacao_ida/volta` no contexto
- [ ] 5.3 Mostrar banner de alerta no dashboard admin

## Task 6: Motivo de Cancelamento (Opcional)
- [x] 6.1 Adicionar campo `motivo_cancelamento` no modelo `Inscricao`
- [x] 6.2 Criar migration
- [x] 6.3 Alterar `CancelTrechoView` para salvar motivo
- [ ] 6.4 Adicionar campo opcional no modal de cancelar
- [ ] 6.5 Exibir motivos na tela admin de inscrições
