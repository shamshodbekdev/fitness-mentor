# Deployment

Target: AlmaLinux 9 (RHEL-compatible) with **CyberPanel / OpenLiteSpeed** already serving the domain,
**systemd** for processes, **PostgreSQL** and a **dedicated Redis**. There is no Docker and no Nginx.
Only 80/443 are public; everything else binds to `127.0.0.1`.

Placeholders: `<DOMAIN>` is the Mini App domain, `<WEB_USER>` the owner of the site's document root
(created by the panel), and `/opt/fitness-mentor` the checkout.

## 1. Prerequisites

```bash
dnf install -y python3.12 git rsync          # Node.js 20.19+ and ffmpeg are also required
curl -LsSf https://astral.sh/uv/install.sh | sh   # or install the uv binary from PyPI
```

PostgreSQL 13+ works. The code uses no version-specific features, and CI tests against 13.

## 2. Code, host user and Redis

```bash
git clone git@github.com:shamshodbekdev/fitness-mentor.git /opt/fitness-mentor
cd /opt/fitness-mentor && cp .env.example .env      # fill in every <…> value
deploy/setup_server.sh                               # fitness user, dirs, fitness-redis
```

`setup_server.sh` creates:

- the system user `fitness` (no login shell)
- `/var/lib/fitness-mentor/media`
- `/var/backups/fitness-mentor`
- `/etc/fitness-mentor/redis-secret.conf` (mode 600)
- `fitness-redis.service`, listening on `127.0.0.1:6381`

Copy the generated Redis password into `REDIS_URL`.

## 3. Database

Create a dedicated role and database (as the `postgres` superuser):

```sql
CREATE ROLE fitness_mentor LOGIN PASSWORD '<strong password>' CONNECTION LIMIT 30;
CREATE DATABASE fitness_mentor OWNER fitness_mentor ENCODING 'UTF8' TEMPLATE template0;
REVOKE ALL ON DATABASE fitness_mentor FROM PUBLIC;
\c fitness_mentor
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
ALTER SCHEMA public OWNER TO fitness_mentor;
```

Set `DATABASE_URL=postgresql+asyncpg://fitness_mentor:<password>@127.0.0.1:5432/fitness_mentor`.
The deploy script applies migrations and seeds the demo content once.

## 4. TLS

Issue the certificate for `<DOMAIN>` in the panel **before** adding the proxy block: the panel may rewrite
the vhost file when it issues certificates. The managed block survives that, because it can be re-applied.

## 5. First deploy

```bash
sudo CHECK_SITES="other-site.example another.example" deploy/deploy.sh --no-pull --vhost
sudo -u fitness /opt/fitness-mentor/backend/.venv/bin/python -m scripts.create_superadmin --username <name>
sudo -u fitness /opt/fitness-mentor/backend/.venv/bin/python -m scripts.generate_placeholder_videos
```

(`create_superadmin` and the generator run from `/opt/fitness-mentor/backend`.)

`deploy.sh` is idempotent:

1. `git pull --ff-only` (skip with `--no-pull`)
2. `uv sync --locked --no-dev`, `alembic upgrade head`, seed only if the database is empty
3. `npm ci`, build the Mini App and the admin assets (Tailwind CLI, self-hosted htmx, Chart.js, SortableJS)
4. publish `webapp/dist` to `/home/<DOMAIN>/public_html`:
   - hashed assets are copied additively, so clients holding an old `index.html` keep working, and pruned after 14 days
   - everything else is mirrored
   - ownership `<WEB_USER>:<group>`, mode 750/640
5. install or refresh the systemd units, then restart **only** `fitness-api` and `fitness-worker`
6. local and public health checks

With `--vhost` it also:

- backs up `vhost.conf` to `vhost.conf.bak-YYYYmmdd-HHMMSS`
- replaces the block between `# BEGIN fitness-mentor` / `# END fitness-mentor`
- runs `lswsctrl restart` (graceful, SIGUSR1)
- verifies `CHECK_SITES` and `<DOMAIN>/api/health`, and restores the backup automatically if anything changed

## 6. OpenLiteSpeed block

`deploy/openlitespeed/fitness-mentor.vhost.conf` adds:

- an `extprocessor` of type `proxy` pointing at `127.0.0.1:8010`
- proxy contexts for `/api/`, `/admin/`, `/tg/` and `/media/`
- `/assets/` with `Cache-Control: public, max-age=31536000, immutable`
- `/` and `/index.html` with `no-cache`, HSTS, `nosniff`, `Referrer-Policy`, `Permissions-Policy` and a CSP that
  allows `https://telegram.org` scripts and Telegram clients as `frame-ancestors`

The SPA fallback (unknown paths → `index.html`) is the published `.htaccess` (`deploy/openlitespeed/htaccess`).
API, admin and media responses get their security headers from the application middleware.

## 7. Telegram

On start, with `BOT_MODE=webhook`, one API worker (guarded by a Redis lock) calls:

- `setWebhook` to `https://<DOMAIN>/tg/webhook/<WEBHOOK_PATH_SECRET>` with `secret_token`
- `setMyCommands` (default scope: `/start`, `/help`, `/language`, `/support`), `setMyDescription` and
  `setMyShortDescription` for UZ and RU
- `setMyCommands` with `BotCommandScopeChat` for every active admin: the public list plus `/panel`, in UZ, RU and
  the no-language fallback. Deactivated admins get their chat scope deleted.
- `setChatMenuButton`, opening the Mini App

Check with:

```bash
curl -s "https://api.telegram.org/bot$BOT_TOKEN/getWebhookInfo"
```

### Admins and the Telegram admin panel

- `SUPERADMIN_IDS=<TG_ID>,<TG_ID>` in `.env` lists the pinned superadmins. Every API start upserts them as active
  superadmins (safe with several workers). They cannot be demoted or deactivated from the panel; remove an ID
  from `.env` and redeploy to unpin it.
- Other admins are added in **Admin → Settings → Admins** by Telegram ID (and optionally a login and password for
  the browser). Their `/panel` command appears in their chat right away, or after their first `/panel`.
- `/panel` (admins only, never in the public menu) replies with a `web_app` button that opens
  `https://<DOMAIN>/admin/tg` inside Telegram. The page sends Telegram's signed `initData` to
  `POST /admin/tg/auth`; the server checks the HMAC, requires `auth_date` within 1 hour
  (`ADMIN_INIT_DATA_MAX_AGE_SECONDS`), burns the hash in Redis for that window (replays are refused), checks that
  the Telegram user is an active admin and creates the normal admin session. No password or 2FA is asked: the
  Telegram account is the factor. The session cookie is `Secure; HttpOnly; SameSite=None; Partitioned` so it
  also works when web.telegram.org frames the page; CSRF tokens still guard every POST.
- Every WebApp login, and every refused attempt with a valid signature, is in the audit log
  (`admin.login_webapp` / `admin.login_webapp_denied`, with the Telegram ID, IP and user agent).
- Browser login with username, password and optional TOTP at `/admin/login` keeps working as a fallback.
- The one-time `/admin <ADMIN_BOOTSTRAP_CODE>` bootstrap still works but is no longer needed.
- Admin pages send `Content-Security-Policy: frame-ancestors 'self' https://web.telegram.org …` instead of
  `X-Frame-Options: DENY`, because Telegram Web embeds WebApps in an iframe.

## 8. Operations

| Task | Command |
|---|---|
| Status | `systemctl status fitness-api fitness-worker fitness-redis` |
| Logs (JSON) | `journalctl -u fitness-api -f` |
| Redeploy | `sudo deploy/deploy.sh` |
| Backups | `systemctl list-timers fitness-backup.timer`, files in `/var/backups/fitness-mentor` |
| Restore | `pg_restore --clean --no-owner -d fitness_mentor <file>.dump` |
| Run a backup now | `sudo systemctl start fitness-backup.service` |
| Reset an admin password | `sudo -u fitness …/python -m scripts.create_superadmin --username <name>` |

### Hardening of the units

All units run as `fitness` with:

- `NoNewPrivileges`, `ProtectSystem=strict`, `ProtectHome`, `PrivateTmp`, `PrivateDevices`
- the kernel, clock and hostname protections, and restricted namespaces
- write access only to `/var/lib/fitness-mentor` (backups: `/var/backups/fitness-mentor`)
- memory caps

`.env` is `fitness:fitness 600`.

### SELinux and firewall

No firewall changes are needed (all backends bind to localhost). If SELinux is enforcing and something is
denied, inspect `ausearch -m avc -ts recent` before applying the smallest targeted fix.
