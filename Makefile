.PHONY: build deploy migrate seed logs restart backup

build:
	docker compose build

deploy:
	docker compose up -d

migrate:
	docker compose exec web python manage.py migrate

seed:
	docker compose exec web python manage.py seed

logs:
	docker compose logs -f

restart:
	docker compose restart

backup:
	cp data/db.sqlite3 data/db.sqlite3.bak.$(shell date +%Y%m%d_%H%M%S)
