#!/bin/bash
# Backup automático do SQLite — rodar via cron a cada hora
# Crontab: 0 * * * * /app/scripts/backup.sh

BACKUP_DIR="/app/data/backups"
DB_PATH="/app/data/db.sqlite3"

mkdir -p "$BACKUP_DIR"

DATE=$(date +%Y%m%d_%H%M%S)
sqlite3 "$DB_PATH" ".backup $BACKUP_DIR/db_$DATE.sqlite3"

# Manter apenas últimos 7 dias
find "$BACKUP_DIR" -name "*.sqlite3" -mtime +7 -delete

echo "Backup criado: db_$DATE.sqlite3"
