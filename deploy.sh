#!/bin/bash
# Nimbus — Deploy em um comando
# Uso: curl -fsSL https://raw.githubusercontent.com/Santgas14/nimbus-platform/main/deploy.sh | bash

set -e

echo "=== Nimbus — Deploy Automático ==="

# 1. Instalar Docker se não tiver
if ! command -v docker &> /dev/null; then
    echo "→ Instalando Docker..."
    curl -fsSL https://get.docker.com | sh
fi

# 2. Clonar repo
if [ ! -d "/opt/nimbus" ]; then
    echo "→ Clonando repositório..."
    git clone https://github.com/Santgas14/nimbus-platform.git /opt/nimbus
fi

cd /opt/nimbus

# 3. Criar .env se não existir
if [ ! -f ".env" ]; then
    echo "→ Criando .env..."
    cp .env.example .env
    # Gerar SECRET_KEY aleatória
    SECRET=$(python3 -c "import secrets; print(secrets.token_urlsafe(50))" 2>/dev/null || openssl rand -base64 50 | tr -d '\n/+=')
    sed -i "s|SECRET_KEY=.*|SECRET_KEY=$SECRET|" .env
    echo ""
    echo "⚠️  Edite /opt/nimbus/.env com seu domínio e credenciais:"
    echo "    nano /opt/nimbus/.env"
    echo ""
fi

# 4. Build + subir + migrate + seed
echo "→ Subindo containers..."
docker compose up -d --build

echo "→ Rodando migrations..."
docker compose exec -T web python manage.py migrate

# Seed apenas se não existir admin
docker compose exec -T web python manage.py shell -c "
from django.contrib.auth.models import User
if not User.objects.filter(is_superuser=True).exists():
    from django.core.management import call_command
    call_command('seed')
    print('→ Seed executado (admin@nimbus.com / admin123)')
else:
    print('→ Admin já existe, pulando seed.')
"

echo ""
echo "✓ Nimbus rodando!"
echo "  Acesse: http://$(hostname -I | awk '{print $1}')"
echo ""
echo "  Comandos úteis:"
echo "    cd /opt/nimbus && make logs    # ver logs"
echo "    cd /opt/nimbus && make update  # atualizar"
echo "    cd /opt/nimbus && make backup  # backup"
