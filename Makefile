.PHONY: up down restart logs update migrate seed backup shell

# Subir tudo
up:
	docker compose up -d --build
	docker compose exec -T web python manage.py migrate

# Parar
down:
	docker compose down

# Restart rápido
restart:
	docker compose restart web

# Logs ao vivo
logs:
	docker compose logs -f web

# Atualizar código (pull + rebuild + migrate)
update:
	git pull
	docker compose up -d --build --remove-orphans
	docker image prune -f
	docker builder prune -f --filter "until=24h"
	docker compose exec -T web python manage.py migrate
	docker compose exec -T web python manage.py collectstatic --noinput

# Rodar migrations
migrate:
	docker compose exec -T web python manage.py migrate

# Seed inicial
seed:
	docker compose exec -T web python manage.py seed

# Backup do banco + uploads
backup:
	@mkdir -p backups
	tar czf backups/nimbus-$$(date +%Y%m%d-%H%M).tar.gz data/
	@echo "✓ Backup salvo em backups/"

# Shell Django
shell:
	docker compose exec web python manage.py shell
