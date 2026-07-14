# Nimbus — Sistema de Transporte Universitário

Sistema de reserva de assentos de ônibus universitário. Django + Tailwind CSS + HTMX, auto-hospedado com Docker + Caddy.

## Stack

- **Backend:** Django 5.1, SQLite, Gunicorn
- **Frontend:** Tailwind CSS (CDN), HTMX
- **Deploy:** Docker Compose + Caddy (HTTPS automático)
- **Mobile:** PWA + Capacitor (APK Android)

## Setup Local (5 comandos)

```bash
python -m venv .venv
.venv\Scripts\activate    # Windows (Linux: source .venv/bin/activate)
pip install -r requirements.txt
python manage.py migrate
python manage.py seed
```

Acesse: http://localhost:8000

### Rodar servidor de desenvolvimento:

```bash
python manage.py runserver
```

## Credenciais de Teste (seed)

| Usuário | Email | Senha | Role | Status |
|---------|-------|-------|------|--------|
| Admin | admin@nimbus.com | admin123 | admin | aprovado |
| João | joao@aluno.com | aluno123 | estudante | aprovado |
| Maria | maria@aluno.com | aluno123 | estudante | aprovado |
| Pedro | pedro@aluno.com | aluno123 | estudante | pendente |
| Ana | ana@aluno.com | aluno123 | estudante | reprovado |
| Lucas | lucas@aluno.com | aluno123 | estudante | incompleto |

## Estrutura do Projeto

```
nimbus/
├── accounts/        # Auth, perfil, onboarding
├── core/            # Dashboard, inscrição, fila, passageiros
├── attendance/      # Chamada, faltas, punições
├── admin_panel/     # Painel admin (cadastros, config, roles, rotas)
├── informes/        # Informes/comunicados
├── nimbus/          # Settings, urls, wsgi
├── templates/       # Templates globais (base, components)
├── static/          # Assets (CSS, JS, icons, manifest)
├── data/            # SQLite + uploads (não versionado)
├── capacitor/       # Config Capacitor para APK Android
├── Dockerfile
├── docker-compose.yml
├── Caddyfile
├── Makefile
└── requirements.txt
```

## Produção (Docker)

```bash
cp .env.example .env
# Edite .env com suas configurações

make build
make deploy
make migrate
make seed  # (primeira vez apenas)
```

### Comandos úteis:

| Comando | Descrição |
|---------|-----------|
| `make build` | Build da imagem Docker |
| `make deploy` | Subir containers (detached) |
| `make migrate` | Rodar migrations no container |
| `make seed` | Popular banco com dados de teste |
| `make logs` | Ver logs em tempo real |
| `make restart` | Reiniciar containers |
| `make backup` | Backup do SQLite (com timestamp) |

### Backup manual:

```bash
make backup
# Gera: data/db.sqlite3.bak.20240101_120000
```

### Docker Compose direto (sem Make):

```bash
docker compose build
docker compose up -d
docker compose exec web python manage.py migrate
docker compose exec web python manage.py seed
docker compose logs -f
```

## Build APK Android

Veja [`capacitor/README.md`](capacitor/README.md) para instruções detalhadas.

Resumo:

```bash
cd capacitor
npm install
npx cap add android
npx cap open android
# Build > Generate Signed Bundle/APK no Android Studio
```

## Variáveis de Ambiente

Veja [`.env.example`](.env.example) para lista completa com comentários.

Variáveis principais:

| Variável | Descrição | Padrão |
|----------|-----------|--------|
| `SECRET_KEY` | Chave secreta Django | (obrigatório) |
| `DEBUG` | Modo debug | `True` |
| `ALLOWED_HOSTS` | Hosts permitidos | `localhost,127.0.0.1` |
| `DOMAIN` | Domínio para deploy | `localhost` |
| `EMAIL_HOST` | Servidor SMTP | — |
| `EMAIL_PORT` | Porta SMTP | `587` |
| `EMAIL_HOST_USER` | Usuário SMTP | — |
| `EMAIL_HOST_PASSWORD` | Senha SMTP | — |
| `VAPID_PRIVATE_KEY` | Chave privada Web Push | — |
| `VAPID_PUBLIC_KEY` | Chave pública Web Push | — |
| `VAPID_EMAIL` | Email de contato VAPID | — |
