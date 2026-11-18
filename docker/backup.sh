#!/bin/bash
# Daily backup of the ERP database and filestore.
# Usage: docker/backup.sh [backup_dir] [retention_days]
# Cron:  0 2 * * * /home/<user>/erp/docker/backup.sh >> /home/<user>/erp-backups/backup.log 2>&1
set -euo pipefail

cd "$(dirname "$0")/.."
BACKUP_DIR="${1:-$HOME/erp-backups}"
RETENTION_DAYS="${2:-14}"
DB_NAME="$(grep -E '^ODOO_DB_NAME=' .env | cut -d= -f2)"
DB_NAME="${DB_NAME:-erp}"
STAMP="$(date +%F_%H%M)"

umask 077
mkdir -p "$BACKUP_DIR"

docker compose exec -T db pg_dump -U odoo --format=custom "$DB_NAME" </dev/null \
    > "$BACKUP_DIR/${DB_NAME}_${STAMP}.dump"
docker compose run --rm -T --no-deps --entrypoint tar odoo \
    -czf - -C /var/lib/odoo/filestore "$DB_NAME" </dev/null \
    > "$BACKUP_DIR/filestore_${DB_NAME}_${STAMP}.tgz"

# Refuse to keep (and rotate against) an obviously broken dump
[ -s "$BACKUP_DIR/${DB_NAME}_${STAMP}.dump" ] || { echo "$(date -Is) empty database dump"; exit 1; }

find "$BACKUP_DIR" -maxdepth 1 -type f \( -name '*.dump' -o -name '*.tgz' \) -mtime +"$RETENTION_DAYS" -delete
echo "$(date -Is) backup ok: $(du -sh "$BACKUP_DIR/${DB_NAME}_${STAMP}.dump" | cut -f1) db, $(du -sh "$BACKUP_DIR/filestore_${DB_NAME}_${STAMP}.tgz" | cut -f1) filestore"
