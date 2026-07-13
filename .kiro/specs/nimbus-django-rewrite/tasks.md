# Implementation Tasks

## Task 1: Scaffold do Projeto Django e Limpeza do FlutterFlow
- [x] 1.1 Deletar arquivos FlutterFlow (lib/, android/, ios/, web/, test/, pubspec.yaml, analysis_options.yaml, README.md antigo)
- [x] 1.2 Criar projeto Django com `django-admin startproject nimbus .`
- [x] 1.3 Criar estrutura de diretórios: static/, templates/, data/
- [x] 1.4 Criar requirements.txt com dependências pinadas (Django==5.1, gunicorn==23.0.0, python-magic-bin==0.4.14, pywebpush==2.0.0, Pillow==10.4.0)
- [x] 1.5 Configurar settings.py completo (TIME_ZONE=America/Fortaleza, SQLite em data/, INSTALLED_APPS, MIDDLEWARE, templates, static files, email console backend, session config)
- [x] 1.6 Criar .gitignore adequado para Python/Django (*.pyc, __pycache__, .venv, data/, .env)

## Task 2: Template Base e Tema Escuro (Tailwind + HTMX)
- [x] 2.1 Criar templates/base.html com Tailwind CSS via CDN, HTMX, meta tags PWA, CSRF header para HTMX
- [x] 2.2 Criar navbar inferior mobile (sticky bottom) com 4 itens: Ticket, Lista, Informes, Perfil usando Tailwind
- [x] 2.3 Criar templates/components/toast.html para notificações inline
- [x] 2.4 Criar templates/components/modal.html componente reutilizável de modal
- [x] 2.5 Criar static/manifest.json para PWA (tema escuro emerald/zinc)
- [x] 2.6 Criar templates/403.html página de acesso negado estilizada

## Task 3: App accounts — Models e Auth Básico
- [x] 3.1 Criar app accounts: `python manage.py startapp accounts`
- [x] 3.2 Implementar modelo Perfil com todos os campos (role, status_analise, nome_completo, cpf, instituicao, curso, ano_ingresso, ano_formatura, rg_url, matricula_url, motivo_rejeicao, push_subscription)
- [x] 3.3 Implementar propriedades: is_complete, cpf_mascarado
- [x] 3.4 Criar signal post_save do User para criar Perfil vazio automaticamente
- [x] 3.5 Configurar accounts/admin.py para Perfil no Django Admin
- [x] 3.6 Criar e rodar migration inicial

## Task 4: App accounts — Views de Login, Registro e Logout
- [x] 4.1 Criar RegisterForm (email, senha, confirmação de senha) com validação
- [x] 4.2 Criar LoginForm customizado
- [x] 4.3 Implementar RegisterView (POST cria User+Perfil em transação atômica)
- [x] 4.4 Implementar LoginView (autenticação com sessão, redirect por status_analise)
- [x] 4.5 Implementar LogoutView (invalida sessão, redirect para login)
- [x] 4.6 Criar templates: login.html, register.html com tema escuro
- [x] 4.7 Configurar accounts/urls.py e incluir no urls.py principal

## Task 5: App accounts — Recuperação de Senha
- [x] 5.1 Configurar Django PasswordResetView, PasswordResetConfirmView com templates customizados
- [x] 5.2 Criar template password_reset_form.html (formulário de e-mail)
- [x] 5.3 Criar template password_reset_done.html (mensagem de sucesso)
- [x] 5.4 Criar template password_reset_confirm.html (nova senha + confirmação)
- [x] 5.5 Criar template password_reset_complete.html (sucesso final)
- [x] 5.6 Configurar EMAIL_BACKEND console para dev

## Task 6: App accounts — Middleware de Perfil e Roles
- [x] 6.1 Implementar ProfileCompletionMiddleware (redireciona por status: incompleto→onboarding, pendente→awaiting, reprovado→rejected)
- [x] 6.2 Implementar RoleAccessMiddleware (/admin-painel/ requer admin, /chamada/ requer admin ou chamada)
- [x] 6.3 Implementar RateLimitMiddleware (5 tentativas login/15min, 3 reset/15min por IP)
- [x] 6.4 Registrar middlewares em settings.py na ordem correta
- [x] 6.5 Criar decorators.py (role_required, approved_required) para uso em views

## Task 7: App accounts — Onboarding (Completar Perfil)
- [x] 7.1 Criar ProfileForm com campos: nome_completo, cpf (validador customizado), instituicao, curso, ano_ingresso, ano_formatura, upload RG, upload matrícula
- [x] 7.2 Implementar validators.py: validate_cpf (11 dígitos), validate_upload (MIME + tamanho 10MB)
- [x] 7.3 Implementar OnboardingView (GET: formulário, POST: salva atomicamente, define status=pendente)
- [x] 7.4 Implementar lógica de upload: gerar UUID filename, salvar em UPLOAD_DIR
- [x] 7.5 Criar template onboarding.html (formulário multi-campo com preview de upload)
- [x] 7.6 Criar template awaiting_review.html (tela de aguardando análise)

## Task 8: App accounts — Tela de Reprovado e Reenvio
- [x] 8.1 Implementar RejectedView (GET: exibe dados reais do perfil + motivo_rejeicao do banco)
- [x] 8.2 Criar template rejected.html (card vermelho com motivo, botão "Corrigir Meus Dados")
- [x] 8.3 Implementar fluxo de reenvio: OnboardingView pré-preenche dados existentes quando status=reprovado
- [x] 8.4 Ao reenviar: atualizar perfil, limpar motivo_rejeicao, setar status=pendente

## Task 9: App accounts — Perfil e Documento Protegido
- [x] 9.1 Implementar ProfileView (GET: exibe perfil completo com CPF mascarado)
- [ ] 9.2 Implementar ProfileEditView (POST via HTMX: edita instituicao/curso sem mudar status)
- [x] 9.3 Implementar ServeDocumentView (verifica ownership ou admin, serve arquivo com FileResponse)
- [x] 9.4 Criar template profile.html (dados pessoais, acadêmicos, documentos, faltas ativas)

## Task 10: App core — Models (ConfiguracaoOnibus, PontoEmbarque, Inscricao)
- [x] 10.1 Criar app core: `python manage.py startapp core`
- [x] 10.2 Implementar modelo ConfiguracaoOnibus (singleton pk=1, campos de capacidade, horários e janela)
- [x] 10.3 Implementar modelo PontoEmbarque (nome, trecho, ordem, ativo, unique_together)
- [x] 10.4 Implementar modelo Inscricao (perfil FK, ponto_ida/volta FK, status_ida/volta, ordem_chegada_ida/volta, UniqueConstraint por perfil)
- [x] 10.5 Implementar classmethod load() no ConfiguracaoOnibus e ativos_ida()/ativos_volta() no PontoEmbarque
- [x] 10.6 Criar e rodar migrations

## Task 11: App core — TimeWindowEngine
- [x] 11.1 Implementar TimeWindowEngine.is_open() com lógica de wrap-around semanal
- [x] 11.2 Implementar TimeWindowEngine.next_opening() para contagem regressiva
- [x] 11.3 Implementar TimeWindowEngine.seconds_until_next() helper
- [ ] 11.4 Testar manualmente com diferentes configurações (mesmo dia, cross-day, cross-week)

## Task 12: App core — QueueService (Fila e Promoção)
- [x] 12.1 Implementar QueueService.get_confirmed_count(trecho)
- [x] 12.2 Implementar QueueService.get_wait_position(inscricao, trecho)
- [x] 12.3 Implementar QueueService.assign_status(inscricao, trecho) com select_for_update
- [x] 12.4 Implementar QueueService.promote_next(trecho) — promove primeiro da fila
- [x] 12.5 Implementar QueueService.demote_excess(trecho) — rebaixa excedentes quando capacidade reduz

## Task 13: App core — Views de Dashboard e Inscrição
- [x] 13.1 Implementar DashboardView (GET: renderiza painel com status, contagem regressiva ou formulário)
- [x] 13.2 Implementar InscricaoView (GET: formulário com pontos ativos, POST: cria/modifica inscrição via QueueService)
- [x] 13.3 Implementar CancelTrechoView (POST: cancela trecho + promote_next)
- [x] 13.4 Implementar StatusPanelFragment (endpoint HTMX leve, retorna partials/status_panel.html)
- [x] 13.5 Implementar CountdownFragment (calcula seconds_until server-side)
- [x] 13.6 Criar templates: dashboard.html, inscricao_form.html, partials/status_panel.html, partials/countdown.html

## Task 14: App core — Lista de Passageiros
- [x] 14.1 Implementar PassageirosView (GET: lista confirmados com abas IDA/VOLTA)
- [x] 14.2 Implementar PassageirosListFragment (HTMX: filtra por trecho e busca por nome)
- [x] 14.3 Criar templates: passageiros.html, partials/passenger_list.html
- [x] 14.4 Agrupar passageiros por PontoEmbarque com separadores visuais
- [x] 14.5 Configurar core/urls.py e registrar no urls.py principal

## Task 15: App attendance — Models (Chamada, Falta, Punicao)
- [ ] 15.1 Criar app attendance: `python manage.py startapp attendance`
- [ ] 15.2 Implementar modelo Chamada (perfil, trecho, presente, registrado_por, consolidada, timestamp)
- [ ] 15.3 Implementar modelo Falta (perfil, trecho, data_falta, data_expiracao, consumida_por_punicao, removida)
- [ ] 15.4 Implementar modelo Punicao (perfil, data_inicio, data_fim, propriedade is_ativa)
- [ ] 15.5 Implementar save() customizado em Falta (auto-calcula data_expiracao) e Punicao (auto-calcula data_fim)
- [ ] 15.6 Criar e rodar migrations

## Task 16: App attendance — PunishmentEngine
- [ ] 16.1 Implementar PunishmentEngine.get_faltas_ativas(perfil) — filtra não expiradas, não consumidas, não removidas
- [ ] 16.2 Implementar PunishmentEngine.get_punicao_ativa(perfil) — retorna punição vigente ou None
- [ ] 16.3 Implementar PunishmentEngine.is_punido(perfil)
- [ ] 16.4 Implementar PunishmentEngine.registrar_falta(perfil, trecho) — cria falta e verifica threshold (>=3 → punição)
- [ ] 16.5 Implementar _aplicar_punicao() — cria Punicao + consome faltas

## Task 17: App attendance — Views de Chamada
- [ ] 17.1 Implementar ChamadaView (GET: lista passageiros confirmados com checkboxes, filtros por ponto e trecho)
- [ ] 17.2 Implementar MarcarPresencaView (POST via HTMX: toggle presença, retorna checkbox atualizado)
- [ ] 17.3 Implementar ConsolidarChamadaView (POST: marca faltas em ausentes, verifica punição, desabilita botão)
- [ ] 17.4 Implementar ChamadaListFragment e ChamadaCountersFragment (HTMX: filtros e contadores)
- [ ] 17.5 Criar templates: chamada.html, partials/passenger_row.html, partials/counters.html
- [ ] 17.6 Configurar attendance/urls.py

## Task 18: App admin_panel — Models e Dashboard
- [ ] 18.1 Criar app admin_panel: `python manage.py startapp admin_panel`
- [ ] 18.2 Implementar modelo AuditLog (executor, acao, descricao, alvo_perfil, timestamp)
- [ ] 18.3 Implementar AdminDashboardView (GET: dashboard com cards de navegação)
- [ ] 18.4 Criar template admin_panel/dashboard.html (menu: Cadastros Pendentes, Config, Roles, Rotas, Informes, Reset)
- [ ] 18.5 Configurar admin_panel/urls.py

## Task 19: App admin_panel — Gestão de Cadastros
- [ ] 19.1 Implementar CadastrosListView (GET: lista perfis com filtro por status via abas HTMX + busca)
- [ ] 19.2 Implementar CadastroDetailView (GET: detalhes + links para documentos + botões aprovar/rejeitar)
- [ ] 19.3 Implementar AprovarCadastroView (POST: atualiza status para aprovado + AuditLog)
- [ ] 19.4 Implementar RejeitarCadastroView (POST: chips de motivo + texto livre, atualiza status=reprovado + motivo + AuditLog)
- [ ] 19.5 Criar templates: cadastros.html, cadastro_detail.html, partials/cadastro_card.html

## Task 20: App admin_panel — Configuração do Ônibus
- [ ] 20.1 Implementar ConfigForm (capacidade, horário_ida, horário_volta, janela completa) com validações
- [ ] 20.2 Implementar ConfigView (GET: formulário pré-preenchido, POST: salva + demote/promote se capacidade mudou + AuditLog)
- [ ] 20.3 Criar template config.html

## Task 21: App admin_panel — Gestão de Roles
- [ ] 21.1 Implementar RolesView (GET: lista alunos aprovados com papel atual + busca HTMX)
- [ ] 21.2 Implementar AlterarRoleView (POST via HTMX: altera role, impede auto-revogação de admin, AuditLog)
- [ ] 21.3 Criar template roles.html (lista com dropdown por aluno, badges de role)

## Task 22: App admin_panel — Gestão de Rotas (Pontos de Embarque)
- [ ] 22.1 Implementar RotasView (GET: lista pontos separados por trecho com ações)
- [ ] 22.2 Implementar AdicionarPontoView (POST via HTMX: cria ponto, valida unicidade nome+trecho)
- [ ] 22.3 Implementar EditarPontoView (POST: atualiza nome)
- [ ] 22.4 Implementar DesativarPontoView (POST: desativa com alerta se há inscrições ativas)
- [ ] 22.5 Implementar ReordenarPontosView (POST: persiste nova ordem)
- [ ] 22.6 Criar template rotas.html (formulário inline de adição + lista com controles)

## Task 23: App admin_panel — Reset Semestral
- [ ] 23.1 Implementar ResetSemestreView (GET: lista instituições com checkboxes + contagem de afetados, POST: executa reset)
- [ ] 23.2 Implementar lógica de reset: deletar matricula_url do filesystem, limpar campo, setar status=incompleto
- [ ] 23.3 Validar que janela não está aberta antes de permitir reset
- [ ] 23.4 Criar template reset_semestre.html (seleção de instituições + modal de confirmação)
- [ ] 23.5 Registrar AuditLog com detalhes

## Task 24: App admin_panel — Histórico de Faltas
- [ ] 24.1 Implementar FaltasHistoricoView (GET: lista faltas e punições de um aluno específico)
- [ ] 24.2 Implementar RemoverFaltaView (POST: soft-delete de falta com motivo + AuditLog)
- [ ] 24.3 Criar templates para visualização do histórico

## Task 25: App informes — Models e Views
- [ ] 25.1 Criar app informes: `python manage.py startapp informes`
- [ ] 25.2 Implementar modelo Informe (titulo, conteudo, publicado_em, ativo, autor)
- [ ] 25.3 Implementar modelo InformeRead (perfil, informe, lido_em, unique_together)
- [ ] 25.4 Implementar InformesListView (GET: lista informes ativos, marca como lidos)
- [ ] 25.5 Implementar InformeCriarView (POST: cria informe, só admin)
- [ ] 25.6 Implementar InformeExcluirView (POST: soft-delete, só admin)
- [ ] 25.7 Implementar InformeBadgeFragment (HTMX: retorna contagem de não lidos para navbar)
- [ ] 25.8 Criar templates: list.html, partials/informe_card.html
- [ ] 25.9 Configurar informes/urls.py

## Task 26: Management Command seed
- [ ] 26.1 Criar accounts/management/commands/seed.py
- [ ] 26.2 Criar admin (admin@nimbus.com / admin123)
- [ ] 26.3 Criar 5 alunos em estados variados (aprovado x2, pendente, reprovado, incompleto)
- [ ] 26.4 Criar ConfiguracaoOnibus com valores padrão
- [ ] 26.5 Criar PontoEmbarque (Pici, Benfica, Centro, Messejana)
- [ ] 26.6 Criar inscrições de exemplo para alunos aprovados

## Task 27: Integração Aluno Punido no Dashboard
- [ ] 27.1 Atualizar DashboardView para verificar PunishmentEngine.is_punido() antes de mostrar formulário
- [ ] 27.2 Exibir card de punição com data de início e liberação quando aluno está punido
- [ ] 27.3 Atualizar ProfileView para exibir faltas ativas e status de punição
- [ ] 27.4 Bloquear InscricaoView com 403 se aluno punido

## Task 28: PWA e Service Worker
- [ ] 28.1 Criar static/js/sw.js (cache de assets estáticos, network-first para HTML)
- [ ] 28.2 Registrar service worker no base.html
- [ ] 28.3 Criar static/icons/ com ícones 192x192 e 512x512 (placeholder)
- [ ] 28.4 Testar instalabilidade via DevTools do Chrome

## Task 29: Web Push Notifications
- [ ] 29.1 Criar endpoint para salvar push subscription no Perfil (POST via JS)
- [ ] 29.2 Criar utility send_push_notification() usando pywebpush
- [ ] 29.3 Criar management command notify_window_open (verifica janela, envia push para todos os aprovados com subscription)
- [ ] 29.4 Adicionar JS no base.html para solicitar permissão e registrar subscription
- [ ] 29.5 Documentar configuração de VAPID keys no .env

## Task 30: Capacitor — Setup e Build Android
- [ ] 30.1 Criar diretório capacitor/ com package.json e capacitor.config.ts apontando para URL de produção
- [ ] 30.2 Adicionar @capacitor/core, @capacitor/android, @capacitor/push-notifications
- [ ] 30.3 Gerar projeto Android com `npx cap add android`
- [ ] 30.4 Configurar ícones e splash screen em resources/
- [ ] 30.5 Documentar processo de build de APK no README

## Task 31: Docker e Deploy de Produção
- [ ] 31.1 Criar Dockerfile (python:3.12-slim, libmagic1, pip install, collectstatic, gunicorn)
- [ ] 31.2 Criar docker-compose.yml (web + caddy, volumes para data/ e staticfiles/)
- [ ] 31.3 Criar Caddyfile com HTTPS automático, headers de segurança, static file serving
- [ ] 31.4 Criar .env.example com todas as variáveis
- [ ] 31.5 Criar Makefile (build, deploy, migrate, seed, logs, restart, backup)
- [ ] 31.6 Criar settings de produção (SECURE_*, SESSION_COOKIE_SECURE, etc.)

## Task 32: README e Documentação Final
- [ ] 32.1 Criar README.md com: visão geral, setup local em 5 comandos, estrutura do projeto
- [ ] 32.2 Documentar credenciais de teste do seed
- [ ] 32.3 Documentar comandos de produção (docker-compose up, backup)
- [ ] 32.4 Documentar processo de build do APK
- [ ] 32.5 Criar .env.example completo com comentários
