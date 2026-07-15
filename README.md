# Nimbus — Transporte Universitário

Sistema de gerenciamento de ônibus fretado para estudantes universitários. Controla inscrições semanais, fila de espera, chamada de presença, e painel administrativo.

## Stack

- **Backend:** Django 5.1 + Gunicorn
- **Frontend:** Templates Django + HTMX + TailwindCSS
- **Banco:** SQLite (adequado para ~60 usuários)
- **Deploy:** Docker + Caddy (HTTPS automático)
- **Push:** Web Push via pywebpush + VAPID

## Apps

| App | Responsabilidade |
|-----|-----------------|
| `accounts` | Autenticação, perfil, onboarding, upload de documentos |
| `core` | Dashboard, inscrições, fila de espera, pontos de embarque |
| `attendance` | Chamada de presença, faltas, punições |
| `admin_panel` | Painel administrativo (aprovações, config, roles, rotas) |
| `informes` | Comunicados para alunos |

## Setup Local

```bash
# 1. Clone e crie virtualenv
git clone <repo-url> && cd nimbus
python -m venv .venv && source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate  # Windows

# 2. Instale dependências
pip install -r requirements.txt

# 3. Configure variáveis de ambiente
cp .env.example .env
# Edite .env com seus valores

# 4. Execute migrações e seed
python manage.py migrate
python manage.py seed

# 5. Rode o servidor
python manage.py runserver
```

## Deploy (Docker)

```bash
# Configure .env com valores de produção (SECRET_KEY, ALLOWED_HOSTS, DOMAIN, etc.)
make build
make deploy
make migrate
```

## Variáveis de Ambiente

| Variável | Obrigatória | Descrição |
|----------|:-----------:|-----------|
| `SECRET_KEY` | Produção | Chave secreta Django (falha se ausente com DEBUG=False) |
| `DEBUG` | Não | `True`/`False` (default: True) |
| `ALLOWED_HOSTS` | Produção | Domínios separados por vírgula |
| `DOMAIN` | Não | Domínio para o Caddy (default: localhost) |
| `EMAIL_HOST` | Produção | SMTP server |
| `EMAIL_PORT` | Não | Porta SMTP (default: 587) |
| `EMAIL_HOST_USER` | Produção | Usuário SMTP |
| `EMAIL_HOST_PASSWORD` | Produção | Senha SMTP |
| `VAPID_PRIVATE_KEY` | Para push | Chave privada VAPID (base64url) |
| `VAPID_PUBLIC_KEY` | Para push | Chave pública VAPID (base64url) |
| `VAPID_EMAIL` | Para push | Email de contato VAPID |

## Comandos Úteis

```bash
make build       # Build da imagem Docker
make deploy      # Sobe containers
make migrate     # Roda migrações
make seed        # Popula dados iniciais
make logs        # Acompanha logs
make backup      # Backup do SQLite
```
