# Contexto e Arquitetura do Sistema — Nimbus Platform

Este repositório contém a plataforma **Nimbus - Transporte Universitário** (Django 5.1, HTMX, TailwindCSS/CSS Customizado, PWA/Capacitor).

---

## 1. Visão Geral e Propósito

O **Nimbus** é uma plataforma web/mobile desenvolvida para a gestão completa do transporte universitário intermunicipal (Pentecoste ↔ Fortaleza). O sistema automatiza o ciclo semanal de viagens:
- Cadastro e análise documental de estudantes;
- Abertura de janelas programadas para inscrição no ônibus de IDA e VOLTA;
- Controle de lotação e fila de espera com promoção automática por ordem de chegada;
- Lista de chamada presencial em tempo real com suporte a modo motorista (sem login) e fiscais de chamada;
- Consolidação de viagens com registro de faltas e suspensão automática por acúmulo de ausências;
- Gamificação (streaks de pontualidade e conquistas);
- Painel administrativo robusto com auditoria, relatórios gerenciais (PDF/XLSX) e mural de comunicados (informes).

---

## 2. Stack Tecnológica

| Camada | Tecnologia | Detalhes & Configurações |
|---|---|---|
| **Backend** | Python 3 + Django 5.1 | Padrão MVT + Class-Based Views (CBVs), Services desacoplados |
| **WSGI Server** | Gunicorn 23.0.0 | Multi-worker |
| **Banco de Dados** | SQLite3 (`data/db.sqlite3`) | Otimizado para concorrência: `timeout: 30s`, transações atômicas com `select_for_update()` para evitar overbooking |
| **Static & Media** | WhiteNoise 6.7.0 / Django serve | Arquivos estáticos servidos pelo WhiteNoise; Uploads sensíveis em `data/uploads/` servidos via view autenticada |
| **Frontend** | Django Templates + HTMX | Reatividade com fragmentos HTML (`partials/`), sem necessidade de SPA complexo |
| **Estilização** | TailwindCSS + Vanilla CSS | Tema Dark FlutterFlow customizado, Google Fonts (`Outfit` + `Inter`), Feather/SVG icons |
| **PWA & Mobile** | Service Worker + Capacitor | PWA instalável (`sw.js` com escopo `/`) e build Android em `capacitor/` (WebView) |
| **Relatórios / I/O** | ReportLab 4.2.5 + OpenPyXL 3.1.5 | Exportação de listas e relatórios em PDF com brasão municipal e planilhas XLSX |
| **Uploads & Imagens** | Pillow 10.4.0 + python-magic | Validação estrita de tipos MIME e formatos (PNG/JPG/PDF) com fallback seguro |
| **Infra & Proxy** | Caddy + Docker Compose | Reverse proxy com HTTPS automático, security headers (CSP, HSTS, X-Frame-Options) |

---

## 3. Mapeamento e Responsabilidade dos Apps

### 3.1. `nimbus/` (Core Config)
- **Papel**: Ponto de entrada e configuração do projeto.
- **Arquivos-chave**:
  - `settings.py`: Configurações de segurança, middlewares customizados, cache file-based para rate limiting, logging de segurança, política de sessões e CSRF.
  - `urls.py`: Roteamento principal, montagem dos apps, rota do Service Worker (`/sw.js`), rota do painel do motorista (`/motorista/`), e páginas institucionais (`/termos/`, `/guia/`).
  - `context_processors.py`: Injeção de variáveis globais nos templates (`vapid_public_key`, `csp_nonce`, `site_branding` com logo/favicon/título).

### 3.2. `accounts/` (Identidade, Acesso & Perfil)
- **Papel**: Gerenciamento de ciclo de vida da conta do estudante, regras de acesso e gamificação.
- **Modelos**:
  - `Perfil`: Extensão OneToOne de `User`. Armazena dados civis (`nome_civil`, `cpf` mascarado), acadêmicos (`instituicao`, `curso`, `ano_ingresso`, `ano_formatura`), contato (`whatsapp`), `role` (`estudante`, `chamada`, `chamada_est`, `admin`), `status_analise` (`incompleto`, `pendente`, `aprovado_prov`, `aprovado`, `reprovado`), gamificação (`streak_atual`, `maior_streak`), rastreamento de plataforma (`ultima_plataforma`: app/web) e solicitações de exclusão de conta.
  - `DocumentoAluno`: Vincula o perfil a um `TipoDocumento` dinâmico, armazenando o arquivo UUID em `data/uploads/`.
  - `EmailVerificationToken`: Token UUID de validação de e-mail com expiração em 24h.
  - `Conquista` e `ConquistaAluno`: Catálogo de badges/conquistas e relação de conquistas desbloqueadas por cada estudante.
- **Serviços & Módulos**:
  - `middleware.py`:
    - `ProfileCompletionMiddleware`: Garante que usuários completem cadastro ou visualizem telas de aguardo/reprovação antes de acessar o sistema.
    - `RoleAccessMiddleware`: Bloqueia `/admin-painel/` e `/chamada/` para perfis sem permissão.
    - `DjangoAdminRestrictionMiddleware`: Bloqueia `/django-admin/` em produção salvo IP em whitelist.
    - `RateLimitMiddleware`: Protege rotas de login/registro contra brute-force com sliding window e bloqueio exponencial.
    - `CSPNonceMiddleware`: Gera nonce criptográfico por request para headers Content-Security-Policy.
  - `gamification.py`: Avalia streaks semanais (`update_streak`), milestones de viagens (`1`, `4`, `10`, `50`, `100`), tempo de resposta na inscrição (`check_early_bird`, `check_inscription_timing`), e promoção na fila (`check_promotion`).
  - `services.py`: `save_upload` (salva com nome UUID único), `format_person_name` (sanitização padrão Title Case com conectivos minúsculos), `send_html_email` (envio assíncrono em daemon thread).

### 3.3. `core/` (Transporte, Janelas de Inscrição & Fila)
- **Papel**: Motor principal do negócio de viagens e inscrições semanais.
- **Modelos**:
  - `ConfiguracaoOnibus`: Singleton (`pk=1`). Define capacidade máxima, horários e dias da IDA e VOLTA, janelas de abertura/fechamento, períodos de blackout de gerenciamento, modo de reset semanal, override manual (`aberto`/`fechado`), `modo_ferias`, senha de acesso do motorista e uploads de branding (logo, favicon, brasão municipal).
  - `PontoEmbarque`: Pontos cadastrados para `ida`, `volta` ou `ambos`, com ordenação customizada.
  - `Inscricao`: Registro de intenção semanal do aluno com status independente para IDA e VOLTA (`confirmado`, `lista_espera`, `cancelado`), timestamps de ordem de chegada (`ordem_chegada_ida/volta`) e data de promoção (`promovido_em`).
  - `TipoDocumento`: Configuração dinâmica de documentos exigidos no cadastro (políticas: `todos`, `novos`, `proximo_reset`; formatos: `imagem`, `pdf`, `ambos`).
  - `Instituicao` e `Curso`: Catálogo de instituições e cursos para selects com preenchimento facilitado.
  - `FAQ`: Perguntas frequentes e guias públicos editáveis pelo admin.
- **Serviços & Módulos**:
  - `TimeWindowEngine`: Validação server-authoritative do estado da janela de inscrições (considera horário semanal, override manual e modo férias), cálculo de contagem regressiva e próximo timestamp de abertura.
  - `ManagementWindowEngine`: Controla o período de blackout de cancelamento/alteração de ponto (fecha X minutos antes do embarque e reabre Y minutos depois).
  - `QueueService`: Gerenciador atômico de fila (`select_for_update`). Atribui vaga ou lista de espera, calcula posição relativa na fila, promove próximo da lista (`promote_next`) disparando e-mail/push/gamificação, e rebaixa excedentes caso a capacidade seja diminuída (`demote_excess`).
  - `motorista.py`: Módulo autônomo para uso do motorista em trânsito. Acesso via PIN fixo sem necessidade de conta no sistema, conferência de passageiros, toggle de presença via HTMX e download direto do PDF de viagem.

### 3.4. `attendance/` (Chamada, Faltas & Punições)
- **Papel**: Controle de presença no embarque e penalidades automáticas.
- **Modelos**:
  - `Chamada`: Registro de presença (`presente=True/False`) de cada perfil por trecho (`ida`/`volta`), fiscal responsável pelo registro e status de consolidação.
  - `Falta`: Gerada na consolidação da chamada para passageiros ausentes. Expira em 30 dias, podendo ser consumida por punição ou justificada/removida pelo administrador.
  - `Punicao`: Bloqueio temporário de 7 dias aplicado automaticamente quando o aluno acumula 3 faltas ativas em 30 dias.
- **Serviços & Módulos**:
  - `PunishmentEngine`:
    - `registrar_falta`: Registra ausência e, se atingir 3 faltas ativas, aplica punição de 7 dias marcando faltas como `consumida_por_punicao=True`.
    - `is_punido` / `get_punicao_ativa`: Verifica bloqueio impedindo novas inscrições.
    - `recontar_punicao`: Recalcula punições se uma falta for justificada/removida pelo admin.
  - `views.py`: Interface de chamada para fiscais (`role in ['admin', 'chamada', 'chamada_est']`) com busca em tempo real, filtros por ponto e consolidação da lista.

### 3.5. `admin_panel/` (Administração, Auditoria & Relatórios)
- **Papel**: Gestão operacional completa, configurações globais e governança de dados.
- **Modelos**:
  - `AuditLog`: Trilha de auditoria para ações críticas de administradores (aprovações, alterações de roles, remoção de faltas, resets, acessos a documentos).
  - `ActivityLog`: Log leve de telemetria e atividades operacionais (inscrições, logins, promoções na fila, punições) com expiração/limpeza periódica.
  - `ViagemSemanal`: Registro histórico consolidado por data/trecho com totais de confirmados, presentes, ausentes e cancelados.
  - `MotivoRejeicao`: Catálogo de justificativas pré-formatadas para agilizar a reprovação de cadastros com problemas.
  - `RelatorioGerado`: Histórico de relatórios gerenciais emitidos pelo sistema.

### 3.6. `informes/` (Mural de Avisos)
- **Papel**: Comunicação direta da coordenação/administração com os estudantes.
- **Modelos**:
  - `Informe`: Comunicado com níveis de prioridade (`normal`, `importante`, `urgente`), autor e status ativo.
  - `InformeRead`: Rastreamento de leitura por perfil para exibição de badges de não lidos.

---

## 4. Diretrizes e Regras de Engenharia

1. **Concorrência e Atomicidade**:
   - Sempre que manipular inscrições ou contagem de vagas, utilize `select_for_update()` dentro de blocos `transaction.atomic()` para manter integridade no SQLite multi-worker.

2. **Frontend & Design System**:
   - Reatividade via HTMX (`hx-get`, `hx-post`, `hx-target`, `hx-swap`) com fragmentos em `partials/`.
   - Paleta Dark FlutterFlow (`#4B39EF`, `#39D2C0`, `#10B981`, `#09090B`, `#18181B`, `#27272A`).
   - Tipografia: **Outfit** para títulos/cabeçalhos e **Inter** para textos e formulários.

3. **Segurança**:
   - Uploads de documentos em `data/uploads/` nunca são acessados via URL estática direta; passam pela view protegida `ServeDocumentView`.
   - Modificações de rotas devem levar em conta as regras em `accounts/middleware.py` (`ProfileCompletionMiddleware`, `RoleAccessMiddleware`, `RateLimitMiddleware`, `DjangoAdminRestrictionMiddleware`).

4. **Comandos de Manutenção e Cron Jobs**:
   - `python manage.py reset_inscricoes`: Reseta inscrições semanais conforme configuração (`reset_mode`).
   - `python manage.py notify_window_open`: Envia lembretes/notificações de abertura de formulário.
   - `python manage.py cleanup_logs`: Remove `ActivityLog` com mais de 3 semanas.
   - `python manage.py purge_deleted_accounts`: Remove definitivamente contas com exclusão solicitada expirada.
