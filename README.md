<div align="center">

<img src="docs/screenshots/banner.webp" alt="Fitness Mentor Mini App screens" width="100%">

# Fitness Mentor

**A Telegram bot and Mini App for a personal fitness trainer.**  
Goal-based 4-week video programs, nutrition plans with calories and macros, supplement guidance,
and paid lifetime access, all inside Telegram.

[![CI](https://github.com/shamshodbekdev/fitness-mentor/actions/workflows/ci.yml/badge.svg)](https://github.com/shamshodbekdev/fitness-mentor/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688?logo=fastapi&logoColor=white)
![aiogram](https://img.shields.io/badge/aiogram-3-2CA5E0?logo=telegram&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![License](https://img.shields.io/badge/license-proprietary-lightgrey)

</div>

---

## Highlights

- **Mini App that feels native.** Telegram theme, BackButton/MainButton, haptics, safe areas, UZ/RU,
  dark and light themes, skeleton loaders, optimistic updates and route-level code splitting.
- **Real program logic on the server.** Weeks unlock after the previous one is finished, exercises unlock
  sequentially (watched ≥ 90 % or marked done), and the free trial is Week 1 · Day 1 · Exercise 1.
- **Protected video.** Short-lived HMAC-signed URLs bound to the viewer, full HTTP Range streaming, a moving
  Telegram-ID watermark, and no download controls.
- **Payments ready for Phase 2.** A `PaymentProvider` interface with a manual card-transfer provider today
  (receipt → admin approval). Click/Payme plug in later without touching the flow. A demo mode is built in.
- **Two admin surfaces in sync.** In the bot: approve or reject receipts, see stats, broadcast, moderate users.
  On the web: dashboard and funnel, payments, users and CSV export, content CMS with drag-and-drop and chunked
  video upload, settings, broadcasts, TOTP 2FA and an audit log.
- **Admin panel inside Telegram.** `/panel` (shown only in admins' chats) opens the full web admin as a WebApp,
  signed in by Telegram identity with no password. It is mobile-first, with a bottom nav, Telegram theme colours,
  BackButton and haptics.
- **Production-minded.** Hardened systemd units, an OpenLiteSpeed reverse proxy, nightly backups, structured
  JSON logs, a global error reporter to a private admin chat, and rate limiting.

## Screenshots

| Home | Program day | Player | Nutrition (light, RU) | Payment |
|:---:|:---:|:---:|:---:|:---:|
| <img src="docs/screenshots/home.webp" width="160"> | <img src="docs/screenshots/day.webp" width="160"> | <img src="docs/screenshots/exercise.webp" width="160"> | <img src="docs/screenshots/nutrition-light-ru.webp" width="160"> | <img src="docs/screenshots/payment.webp" width="160"> |

| Onboarding | Paywall | Profile | Farma | Goal |
|:---:|:---:|:---:|:---:|:---:|
| <img src="docs/screenshots/onboarding.webp" width="160"> | <img src="docs/screenshots/paywall.webp" width="160"> | <img src="docs/screenshots/profile.webp" width="160"> | <img src="docs/screenshots/farma.webp" width="160"> | <img src="docs/screenshots/goal.webp" width="160"> |

## Tech stack

| Layer | Technology |
|---|---|
| Bot | aiogram 3 (webhook in production, polling in development), Redis FSM |
| API and admin | FastAPI, Uvicorn, Jinja2, HTMX, Tailwind CSS |
| Data | PostgreSQL, SQLAlchemy 2 (async, asyncpg), Alembic |
| Jobs | arq on a dedicated Redis (broadcasts, reminders, scheduled jobs) |
| Mini App | React 18, TypeScript (strict), Vite, Tailwind CSS 4, TanStack Query, Zustand, Framer Motion, `@telegram-apps/sdk-react` |
| Media | Local storage abstraction (S3-ready), ffmpeg/ffprobe, signed URLs |
| Quality | ruff, mypy (strict), pytest (+ aiogram test kit), ESLint, Prettier, Vitest, GitHub Actions |
| Ops | OpenLiteSpeed reverse proxy, systemd, nightly `pg_dump` |

## Architecture

```mermaid
flowchart LR
  U[Telegram user] -->|chat| TG[Telegram Bot API]
  U -->|Mini App| OLS
  A[Trainer / admins] -->|/admin| OLS
  TG -->|webhook + secret token| OLS
  subgraph Server
    OLS[OpenLiteSpeed<br/>TLS, static SPA, proxy] -->|/api /admin /tg /media| API[fitness-api<br/>FastAPI + aiogram]
    API --> PG[(PostgreSQL)]
    API --> R[(Redis<br/>FSM, cache, queue)]
    W[fitness-worker<br/>arq] --> PG
    W --> R
    API --> M[(Media storage)]
    B[fitness-backup.timer] --> PG
  end
  API -->|notifications| TG
  W -->|broadcasts, reminders| TG
```

More detail: [docs/architecture.md](docs/architecture.md) · [docs/api.md](docs/api.md) · [docs/deployment.md](docs/deployment.md)

## Project structure

```
backend/
  app/
    api/          Mini App REST API (v1), auth, media streaming, webhook
    admin/        web admin panel (routes, Jinja templates, static)
    bot/          handlers, keyboards, middlewares, filters, states, notifier
    core/         config, database, Redis, logging, security, app context
    models/       SQLAlchemy models
    repositories/ all database access
    services/     business logic (no aiogram/FastAPI imports)
    payments/     PaymentProvider interface, manual card provider
    media/        storage abstraction, ffmpeg helpers
    worker/       broadcasts and reminders (arq)
    i18n/         UZ/RU bot texts
  migrations/     Alembic
  scripts/        seed, create_superadmin, generate_placeholder_videos, dev_init_data
  tests/          pytest suite (isolated Postgres schema per run)
webapp/           React Mini App + admin asset build
deploy/           systemd units, OpenLiteSpeed block, deploy and backup scripts
docs/             architecture, API, deployment, screenshots
```

## Quick start (local)

Requirements: Python 3.12, [uv](https://docs.astral.sh/uv/), Node.js 20.19+, PostgreSQL 13+, Redis 6+, ffmpeg.

```bash
cp .env.example .env               # fill in BOT_TOKEN, DATABASE_URL, REDIS_URL and the secrets
make install                       # uv sync + npm ci
make migrate seed                  # schema + demo content
make videos                        # branded placeholder videos (optional)
make superadmin u=admin            # web admin with a generated password

make dev-api                       # http://127.0.0.1:8010  (/admin, /api/docs)
make dev-bot                       # bot in polling mode
make dev-worker                    # broadcasts and reminders
make dev-web                       # http://localhost:5173  (proxies /api and /media)
```

Outside Telegram the Mini App needs launch parameters. `python -m scripts.dev_init_data --tg-id 1 --hash`
prints a signed `#tgWebApp…` hash to append to the URL.

`make check` runs lint, type checks and all tests. `make cov` adds the coverage gate (≥ 80 % on services,
payments and security).

## Configuration

| Variable | Purpose |
|---|---|
| `APP_NAME` | Display name (default "Fitness Mentor") |
| `ENVIRONMENT` | `dev` \| `prod` (JSON logs, no API docs in prod) |
| `PUBLIC_URL` | Mini App origin (`https://<DOMAIN>`); also CORS and webhook base |
| `BOT_TOKEN` | Telegram bot token |
| `BOT_MODE` | `polling` (dev) \| `webhook` (prod) |
| `WEBHOOK_PATH_SECRET`, `WEBHOOK_SECRET_TOKEN` | Secret webhook path and `X-Telegram-Bot-Api-Secret-Token` |
| `SUPERADMIN_IDS` | Pinned superadmin Telegram IDs (synced on start, cannot be demoted) |
| `ADMIN_IDS` | Legacy alias of `SUPERADMIN_IDS` |
| `ADMIN_BOOTSTRAP_CODE` | Optional one-time code: the first user to send `/admin <code>` becomes superadmin |
| `ADMIN_INIT_DATA_MAX_AGE_SECONDS` | Maximum age of `initData` for the Telegram admin login (3600) |
| `ERROR_CHAT_ID` | Where tracebacks go (defaults to the first `SUPERADMIN_IDS` entry, then the first bot superadmin) |
| `DATABASE_URL`, `DB_POOL_SIZE`, `DB_MAX_OVERFLOW` | PostgreSQL (asyncpg) |
| `REDIS_URL` | Redis (FSM, cache, rate limits, job queue) |
| `MEDIA_ROOT`, `MEDIA_ACCEL` | Media directory outside the web root; optional `X-LiteSpeed-Location` |
| `JWT_SECRET`, `JWT_TTL_SECONDS` | Mini App session tokens (15 min by default) |
| `INIT_DATA_MAX_AGE_SECONDS` | Maximum age of Telegram `initData` (24 h) |
| `MEDIA_SIGNING_KEY`, `MEDIA_URL_TTL_SECONDS` | Signed media URLs |
| `ADMIN_SESSION_SECRET` | Reserved for admin session signing |
| `API_HOST`, `API_PORT` | Bind address (`127.0.0.1:8010`) |
| `PAYMENT_MODE` | `demo` (DEMO badge, placeholder cards) \| `live` |

Price, card details, the support contact and bot texts are edited at runtime in **Admin → Settings**.

## Admin access

| Way in | How | Second factor |
|---|---|---|
| Telegram (recommended) | Send `/panel` to the bot and tap **Open panel**. The page validates Telegram `initData` (HMAC, ≤ 1 h, one-time) | Telegram account |
| Browser | `https://<DOMAIN>/admin/login` with username and password | Optional TOTP |

- `SUPERADMIN_IDS` (comma-separated Telegram IDs) are synced as superadmins on every start and cannot be
  demoted or deactivated from the panel.
- Other admins are added by Telegram ID in **Settings → Admins** as `moderator`, `admin` or `superadmin`. The
  same role checks apply in Telegram and in the browser.
- `/panel` is never in the public command list. Admins get it through a per-chat command scope, and for everyone
  else it behaves like an unknown command.
- Every login (password or WebApp) is written to the audit log with the IP and user agent.

## Deployment

Production runs on AlmaLinux with OpenLiteSpeed and systemd: no Docker, and nothing listens publicly except 80/443.
A single idempotent script pulls, syncs dependencies, migrates, builds, publishes the SPA and restarts only
this project's units. See [docs/deployment.md](docs/deployment.md).

```bash
sudo deploy/deploy.sh                       # regular redeploy
sudo CHECK_SITES="a.example b.example" deploy/deploy.sh --vhost   # also (re)apply the proxy block
```

## Roadmap (Phase 2)

- Real card details and live mode (`PAYMENT_MODE=live`)
- `ClickProvider` and `PaymeProvider` behind the existing `PaymentProvider` interface
- Real exercise videos uploaded through the admin panel (no code changes needed)
- Farma courses written by the trainer in the CMS
- S3-compatible media storage and `X-LiteSpeed-Location` offloading

## License

Proprietary, all rights reserved. See [LICENSE](LICENSE).
