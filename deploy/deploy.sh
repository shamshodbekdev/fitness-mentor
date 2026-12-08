#!/usr/bin/env bash
# Idempotent (re)deploy of Fitness Mentor on a host with OpenLiteSpeed + systemd. Run as root.
#
#   deploy/deploy.sh                 # pull, sync deps, migrate, build, publish, restart our units
#   deploy/deploy.sh --no-pull       # deploy the current checkout
#   deploy/deploy.sh --vhost         # also (re)apply the OpenLiteSpeed vhost block + graceful reload
#
# Environment overrides: DOMAIN, WEB_ROOT, VHOST_CONF, CHECK_SITES ("a.com b.com" to verify after reload)
set -euo pipefail

APP_DIR=$(cd "$(dirname "$0")/.." && pwd)
PULL=1
VHOST=0
for arg in "$@"; do
  case "$arg" in
    --no-pull) PULL=0 ;;
    --vhost) VHOST=1 ;;
    *) echo "unknown option: $arg" >&2; exit 2 ;;
  esac
done

env_get() { sed -n "s/^$1=//p" "$APP_DIR/.env" | tail -1 | sed 's/^"\(.*\)"$/\1/'; }
PUBLIC_URL=$(env_get PUBLIC_URL)
DOMAIN=${DOMAIN:-${PUBLIC_URL#https://}}
DOMAIN=${DOMAIN%%/*}
WEB_ROOT=${WEB_ROOT:-/home/$DOMAIN/public_html}
VHOST_CONF=${VHOST_CONF:-/usr/local/lsws/conf/vhosts/$DOMAIN/vhost.conf}
APP_NAME=$(env_get APP_NAME)

step() { printf '\n\033[1;32m▶ %s\033[0m\n' "$*"; }
[[ $EUID -eq 0 ]] || { echo "run as root" >&2; exit 1; }
[[ -d "$WEB_ROOT" ]] || { echo "web root not found: $WEB_ROOT" >&2; exit 1; }

if [[ $PULL -eq 1 ]]; then
  step "git pull"
  git -C "$APP_DIR" pull --ff-only
fi

step "backend dependencies"
cd "$APP_DIR/backend"
uv sync --locked --no-dev --quiet

step "database migrations"
uv run --no-dev alembic upgrade head

step "seed (only if empty) and settings defaults"
uv run --no-dev python -m scripts.seed

step "Mini App + admin assets"
cd "$APP_DIR/webapp"
npm ci --no-audit --no-fund --loglevel=error
VITE_APP_NAME="${APP_NAME:-Fitness Mentor}" npm run build --silent
npm run build:admin --silent

step "publish static files → $WEB_ROOT"
WEB_USER=$(stat -c %U "$WEB_ROOT")
WEB_GROUP=$(stat -c %G "$WEB_ROOT")
# Hashed assets are published additively: a client holding a cached index.html keeps working.
rsync -a "$APP_DIR/webapp/dist/assets/" "$WEB_ROOT/assets/"
find "$WEB_ROOT/assets" -type f -mtime +14 -delete
rsync -a --delete --exclude '.well-known/' --exclude '.htaccess' --exclude 'assets/' \
  "$APP_DIR/webapp/dist/" "$WEB_ROOT/"
install -m 640 "$APP_DIR/deploy/openlitespeed/htaccess" "$WEB_ROOT/.htaccess"
chown -R "$WEB_USER:$WEB_GROUP" "$WEB_ROOT"
find "$WEB_ROOT" -type d -exec chmod 750 {} +
find "$WEB_ROOT" -type f -exec chmod 640 {} +

step "runtime ownership"
chown fitness:fitness "$APP_DIR/.env" && chmod 600 "$APP_DIR/.env"
chown -R fitness:fitness /var/lib/fitness-mentor /var/backups/fitness-mentor

step "systemd units"
changed=0
for unit in fitness-redis.service fitness-api.service fitness-worker.service fitness-backup.service fitness-backup.timer; do
  if ! cmp -s "$APP_DIR/deploy/systemd/$unit" "/etc/systemd/system/$unit"; then
    install -m 644 "$APP_DIR/deploy/systemd/$unit" "/etc/systemd/system/$unit"
    changed=1
  fi
done
[[ $changed -eq 1 ]] && systemctl daemon-reload
systemctl enable --quiet fitness-redis fitness-api fitness-worker fitness-backup.timer
systemctl start fitness-redis fitness-backup.timer
systemctl restart fitness-api fitness-worker

step "health check (local)"
for _ in $(seq 1 30); do
  if curl -fsS http://127.0.0.1:8010/api/health >/dev/null 2>&1; then ok=1; break; fi
  sleep 1
done
[[ ${ok:-0} -eq 1 ]] || { journalctl -u fitness-api -n 40 --no-pager; exit 1; }
curl -fsS http://127.0.0.1:8010/api/health; echo
systemctl is-active fitness-worker

if [[ $VHOST -eq 1 ]]; then
  step "OpenLiteSpeed vhost"
  sites=(${CHECK_SITES:-})
  declare -A before
  for s in "${sites[@]}"; do before[$s]=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "https://$s/"); done
  out=$("$APP_DIR/deploy/openlitespeed/apply-vhost.sh" "$VHOST_CONF")
  echo "$out"
  if ! grep -q "vhost unchanged" <<<"$out"; then
    backup=$(sed -n 's/^backup: //p' <<<"$out")
    /usr/local/lsws/bin/lswsctrl restart   # graceful (SIGUSR1)
    sleep 4
    bad=0
    for s in "${sites[@]}"; do
      now=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "https://$s/")
      echo "  $s: ${before[$s]} → $now"
      [[ "$now" == "${before[$s]}" ]] || bad=1
    done
    code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "https://$DOMAIN/api/health")
    echo "  $DOMAIN/api/health: $code"
    [[ "$code" == "200" ]] || bad=1
    if [[ $bad -eq 1 ]]; then
      echo "!! verification failed: restoring $backup and reloading" >&2
      cat "$backup" >"$VHOST_CONF"
      /usr/local/lsws/bin/lswsctrl restart
      exit 1
    fi
  fi
fi

step "public health check"
if curl -fsS "https://$DOMAIN/api/health"; then
  echo
  echo "deploy finished"
else
  echo "!! https://$DOMAIN/api/health is not reachable: apply the vhost block with --vhost" >&2
  exit 1
fi
