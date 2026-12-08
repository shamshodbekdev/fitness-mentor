#!/usr/bin/env bash
# Nightly logical backup of the Fitness Mentor database. Keeps the last 7 days.
# Reads DATABASE_URL from the environment (systemd EnvironmentFile) and never logs secrets.
set -euo pipefail
umask 077

BACKUP_DIR=${BACKUP_DIR:-/var/backups/fitness-mentor}
KEEP_DAYS=${KEEP_DAYS:-7}
: "${DATABASE_URL:?DATABASE_URL is not set}"

# postgresql+asyncpg://user:password@host:port/db  →  libpq environment variables
url=${DATABASE_URL#*://}
creds=${url%%@*}
hostpart=${url#*@}
export PGUSER=${creds%%:*}
export PGPASSWORD=${creds#*:}
hostport=${hostpart%%/*}
export PGHOST=${hostport%%:*}
export PGPORT=${hostport##*:}
export PGDATABASE=${hostpart#*/}
[[ "$PGPORT" == "$PGHOST" ]] && export PGPORT=5432

stamp=$(date +%Y%m%d-%H%M%S)
target="$BACKUP_DIR/${PGDATABASE}-${stamp}.dump"
pg_dump --format=custom --compress=6 --no-owner --no-privileges --file="$target.partial"
mv "$target.partial" "$target"
find "$BACKUP_DIR" -maxdepth 1 -name "${PGDATABASE}-*.dump" -mtime +"$((KEEP_DAYS - 1))" -delete
echo "backup ok: $(basename "$target") ($(du -h "$target" | cut -f1))"
