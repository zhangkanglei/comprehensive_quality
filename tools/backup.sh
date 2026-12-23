#!/bin/bash
# 每日数据库 + 上传文件备份，保留 30 天
# 用法：0 2 * * * root /srv/cq/tools/backup.sh >> /var/log/cq-backup.log 2>&1
set -euo pipefail

APP_DIR="$(cd "$(dirname "$0")/.." && pwd)"
BACKUP_DIR="${BACKUP_DIR:-/srv/backup/cq}"
KEEP_DAYS="${KEEP_DAYS:-30}"

# 读取 .env
if [ -f "$APP_DIR/.env" ]; then
  set -a
  # shellcheck disable=SC1091
  . "$APP_DIR/.env"
  set +a
fi

STAMP="$(date +%F_%H%M)"
mkdir -p "$BACKUP_DIR"

echo "[$(date '+%F %T')] start backup"

mysqldump \
  -h "${MYSQL_HOST:-127.0.0.1}" \
  -P "${MYSQL_PORT:-3306}" \
  -u "${MYSQL_USER:?MYSQL_USER required}" \
  -p"${MYSQL_PASSWORD:?MYSQL_PASSWORD required}" \
  --single-transaction --quick --default-character-set=utf8mb4 \
  "${MYSQL_DATABASE:-comprehensive_quality}" \
  | gzip > "$BACKUP_DIR/db_${STAMP}.sql.gz"

echo "[$(date '+%F %T')] db -> $BACKUP_DIR/db_${STAMP}.sql.gz"

if [ -d "$APP_DIR/app/uploads" ]; then
  tar czf "$BACKUP_DIR/uploads_${STAMP}.tar.gz" -C "$APP_DIR/app" uploads
  echo "[$(date '+%F %T')] uploads -> $BACKUP_DIR/uploads_${STAMP}.tar.gz"
fi

find "$BACKUP_DIR" -name '*.gz' -type f -mtime +"$KEEP_DAYS" -delete
echo "[$(date '+%F %T')] done, kept $KEEP_DAYS days"
