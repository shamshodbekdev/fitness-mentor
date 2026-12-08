#!/usr/bin/env bash
# One-time, idempotent host preparation for Fitness Mentor (run as root).
# Creates the service user, runtime directories and the dedicated Redis instance.
# The PostgreSQL role/database are created separately (see docs/deployment.md).
set -euo pipefail

APP_DIR=${APP_DIR:-/opt/fitness-mentor}
DATA_DIR=/var/lib/fitness-mentor
BACKUP_DIR=/var/backups/fitness-mentor
ETC_DIR=/etc/fitness-mentor

id fitness >/dev/null 2>&1 || useradd --system --home-dir "$DATA_DIR" --no-create-home \
  --shell /sbin/nologin --user-group fitness

install -d -o fitness -g fitness -m 750 "$DATA_DIR" "$DATA_DIR"/{media,redis,tmp} \
  "$DATA_DIR"/media/{videos,posters,receipts,uploads} "$BACKUP_DIR"
install -d -o root -g fitness -m 750 "$ETC_DIR"

if [[ ! -f "$ETC_DIR/redis-secret.conf" ]]; then
  pw=$(tr -dc 'A-Za-z0-9' </dev/urandom | head -c 40)
  printf 'requirepass %s\n' "$pw" >"$ETC_DIR/redis-secret.conf"
  echo "Generated Redis password. Put it into REDIS_URL in $APP_DIR/.env:"
  echo "  REDIS_URL=redis://:<password from $ETC_DIR/redis-secret.conf>@127.0.0.1:6381/0"
fi
chown fitness:fitness "$ETC_DIR/redis-secret.conf"
chmod 600 "$ETC_DIR/redis-secret.conf"

if [[ -f "$APP_DIR/.env" ]]; then
  chown fitness:fitness "$APP_DIR/.env"
  chmod 600 "$APP_DIR/.env"
fi

install -m 644 "$APP_DIR/deploy/systemd/fitness-redis.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now fitness-redis
echo "fitness-redis: $(systemctl is-active fitness-redis)"
