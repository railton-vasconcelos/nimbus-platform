# Implementation Tasks — Security Hardening

## Task 1: Rate Limiting no Registro e Logging de Falhas de Login
- [x] 1.1 Adicionar `/conta/registro/` ao dict `LIMITS` no `RateLimitMiddleware` (máx 3 tentativas / 15 min por IP)
- [x] 1.2 Adicionar logging (`logger.warning`) com IP e e-mail em tentativas de login falhas no `LoginView`
- [x] 1.3 Adicionar logging (`logger.warning`) com IP em tentativas de registro falhas ou bloqueadas por rate limit
- [x] 1.4 Configurar `LOGGING` no `settings.py` para gravar logs de segurança em arquivo (`data/logs/security.log`) com rotação

## Task 2: Corrigir Extração de IP Real (X-Forwarded-For)
- [x] 2.1 Refatorar `_get_client_ip()` no `RateLimitMiddleware` para usar apenas o **último** IP adicionado pelo Caddy (rightmost no XFF), não o primeiro (que pode ser spoofado pelo cliente)
- [x] 2.2 Documentar no Caddyfile que ele deve setar o header `X-Real-IP` ou usar `trusted_proxies` para garantir integridade
- [x] 2.3 Adicionar fallback seguro: se `X-Forwarded-For` não existir, usar `REMOTE_ADDR`

## Task 3: Implementar Verificação de E-mail no Registro
- [x] 3.1 Criar modelo `EmailVerificationToken` em `accounts/models.py` (user FK, token UUID, created_at, expires_at, used bool)
- [x] 3.2 Alterar `RegisterView` para NÃO logar o usuário automaticamente — em vez disso, criar token de verificação e enviar e-mail com link
- [x] 3.3 Criar view `VerifyEmailView` que aceita o token na URL, valida expiração (24h), marca o User como ativo e loga
- [x] 3.4 Alterar settings: setar `User.is_active = False` no registro até verificação (ou criar campo `email_verified` no Perfil e checar no `ProfileCompletionMiddleware`)
- [x] 3.5 Criar template de e-mail `registration/email_verification.html` com link de ativação
- [x] 3.6 Criar template `accounts/email_verification_sent.html` (tela pós-registro informando que o e-mail foi enviado)
- [x] 3.7 Criar template `accounts/email_verification_invalid.html` (token expirado ou já usado)
- [x] 3.8 Adicionar URL `/conta/verificar-email/<uuid:token>/` no `accounts/urls.py`
- [x] 3.9 Adicionar rate limit ao endpoint de reenvio de verificação (se implementado)

## Task 4: Eliminar Enumeração de E-mail
- [x] 4.1 Alterar `RegisterForm.clean_email()` para NÃO revelar se o e-mail já existe — aceitar o form silenciosamente e enviar e-mail diferenciado (se já existe, enviar "você já tem conta, use recuperar senha"; se não existe, enviar link de verificação)
- [x] 4.2 Alterar `RegisterView` para sempre redirecionar à mesma tela de sucesso independente de o e-mail já existir ou não
- [x] 4.3 Garantir que a view de reset de senha (`PasswordResetView`) também não diferencie e-mails existentes de inexistentes (Django já faz isso por padrão — validar)

## Task 5: Hardening do ServeDocumentView
- [x] 5.1 Adicionar header `Content-Disposition: attachment; filename="{filename}"` na resposta do `ServeDocumentView`
- [x] 5.2 Setar `Content-Type` explícito baseado na extensão do arquivo (mapeamento `.pdf`→`application/pdf`, `.jpg/.jpeg`→`image/jpeg`, `.png`→`image/png`)
- [x] 5.3 Adicionar header `X-Content-Type-Options: nosniff` na resposta (defesa em profundidade além do Caddy)
- [x] 5.4 Logar no `AuditLog` quando um admin acessa documento de outro usuário (registrar executor, ação=DOCUMENTO_ACESSADO, alvo_perfil)
- [x] 5.5 Adicionar ação `DOCUMENTO_ACESSADO` ao enum `AuditLog.Acao`

## Task 6: Aumentar Requisitos de Senha
- [x] 6.1 Alterar `MinimumLengthValidator` em `settings.py` de `min_length: 6` para `min_length: 8`
- [x] 6.2 Atualizar placeholder e mensagens no `RegisterForm` para refletir "Mínimo 8 caracteres"
- [x] 6.3 Verificar que o `ProfileForm` e qualquer referência a "6 caracteres" seja atualizada

## Task 7: Proteção do Django Admin em Produção
- [x] 7.1 Adicionar bloco no `Caddyfile` para restringir `/django-admin/` apenas a IPs específicos (ou retornar 404 para público geral)
- [x] 7.2 Alternativa: adicionar middleware que retorna 404 para `/django-admin/` quando `DEBUG=False`, a menos que o IP esteja em uma whitelist configurável via env var `ADMIN_ALLOWED_IPS`
- [x] 7.3 Documentar a configuração de IPs permitidos no `.env.example`

## Task 8: Sessão — Re-autenticação para Ações Destrutivas
- [x] 8.1 Criar decorator/mixin `RecentAuthRequiredMixin` que verifica se o último login foi há menos de 15 minutos (usando `request.session['_auth_time']` ou similar), caso contrário redireciona para tela de confirmação de senha
- [x] 8.2 Criar view `ConfirmPasswordView` (GET: formulário de senha, POST: valida senha e atualiza timestamp na sessão)
- [x] 8.3 Criar template `accounts/confirm_password.html`
- [x] 8.4 Aplicar o mixin em: `ResetSemestreView` (POST), `AdminZerarInscricoesView`, `AlterarRoleView` (alteração para/de admin)
- [x] 8.5 Setar `request.session['_auth_time']` no login bem-sucedido no `LoginView`

## Task 9: ImportarCSVView — Limite de Tamanho de Arquivo
- [x] 9.1 Adicionar verificação de `csv_file.size` antes de `csv_file.read()` — rejeitar se > 1MB com mensagem de erro
- [x] 9.2 Adicionar `DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024` no `settings.py` (limite global do Django para uploads em memória)
- [x] 9.3 Limitar número máximo de linhas processadas no CSV (ex: 500) para prevenir abuse

## Task 10: Eliminar `unsafe-inline` do CSP (Script)
- [x] 10.1 Criar context processor que gera um nonce CSP aleatório por request e injeta no template como `{{ csp_nonce }}`
- [x] 10.2 Atualizar `base.html` para adicionar `nonce="{{ csp_nonce }}"` em todas as tags `<script>` inline
- [x] 10.3 Atualizar o Caddyfile para usar `script-src 'self' 'nonce-{placeholder}'` — OU implementar via middleware Django que seta o header `Content-Security-Policy` com o nonce gerado
- [x] 10.4 Verificar que HTMX e outros scripts inline continuam funcionando com nonce
- [x] 10.5 Se implementação via nonce for complexa demais, documentar como melhoria futura e manter `unsafe-inline` com comentário explicativo

## Task 11: Push Subscription — Validação de Schema
- [x] 11.1 Adicionar validação de schema no `SavePushSubscriptionView`: o JSON deve ter exatamente as chaves `endpoint` (str, URL https), `keys` (dict com `p256dh` str e `auth` str), e opcionalmente `expirationTime`
- [x] 11.2 Rejeitar qualquer campo extra no JSON (não salvar dados arbitrários no banco)
- [x] 11.3 Limitar tamanho máximo de `endpoint` (2048 chars) e `keys.p256dh`/`keys.auth` (512 chars cada)

## Task 12: Logging e Monitoramento de Segurança
- [x] 12.1 Configurar Django `LOGGING` com handler para arquivo de segurança (`data/logs/security.log`)
- [x] 12.2 Adicionar log em: login falho, rate limit atingido, acesso negado (403), tentativa de path traversal no ServeDocumentView
- [x] 12.3 Adicionar log de acesso de admin a documentos sensíveis
- [x] 12.4 Criar management command `cleanup_logs` para rotacionar logs antigos (>30 dias)
- [x] 12.5 Adicionar volume `./data/logs` no `docker-compose.yml` para persistência dos logs
