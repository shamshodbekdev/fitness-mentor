# Architecture

## Processes

| Unit | What it runs | Listens |
|---|---|---|
| `fitness-api` | Uvicorn (2 workers): Mini App API, web admin, Telegram webhook, protected media | `127.0.0.1:8010` |
| `fitness-worker` | arq worker: broadcasts, scheduled broadcasts, workout reminders | — |
| `fitness-redis` | Dedicated Redis (FSM, cache, rate limits, job queue), password protected | `127.0.0.1:6381` |
| `fitness-backup.timer` | Nightly `pg_dump` (custom format), 7-day retention | — |

OpenLiteSpeed terminates TLS, serves the built Mini App from the document root and proxies
`/api/`, `/admin/`, `/tg/` and `/media/` to `fitness-api`.

## Layers

```mermaid
flowchart TB
  subgraph Entry
    BOT[bot/ handlers<br/>aiogram routers]
    API[api/ routes<br/>FastAPI]
    ADM[admin/ routes<br/>Jinja + HTMX]
    WRK[worker/<br/>arq jobs]
  end
  SVC[services/<br/>business rules, no framework imports]
  REPO[repositories/<br/>all SQL]
  DB[(PostgreSQL)]
  BOT --> SVC
  API --> SVC
  ADM --> SVC
  WRK --> SVC
  SVC --> REPO --> DB
```

- Handlers and routes stay thin: they parse input, call a service, commit and render.
- `services/` holds the rules (progression, payments, access, targets) and is framework-free, so the bot,
  the web admin and the API share one implementation. `services/progression.py` is pure and exhaustively tested.
- Outbound Telegram messages go through the `Notifier` protocol (`services/notifier.py`). The bot layer
  implements it (`bot/notifier.py`), and tests use a recording fake.

## Data model

```mermaid
erDiagram
  users ||--o| user_profiles : has
  users ||--o{ weight_logs : logs
  users ||--o| reminders : configures
  users ||--o{ exercise_progress : tracks
  users ||--o{ payments : makes
  users ||--o{ access_grants : holds
  users ||--o{ funnel_events : emits
  users ||--o{ support_messages : writes
  goals ||--o| programs : has
  programs ||--o{ weeks : "4"
  weeks ||--o{ days : "4"
  days ||--o{ exercises : "7-10"
  exercises }o--o| videos : plays
  goals ||--o| nutrition_plans : has
  nutrition_plans ||--o{ plan_days : "7"
  plan_days ||--o{ meals : has
  meals ||--o{ meals : "alternative_of"
  meals ||--o{ meal_items : contains
  payments ||--o{ payment_receipts : has
  admin_users ||--o{ audit_log : performs
  admin_users ||--o{ broadcasts : creates
```

Also `supplement_guides`, `farma_courses` (section × tier), and `settings` (key → JSONB).

Design notes:

- **Translations.** Content has paired `*_uz` / `*_ru` columns. There are exactly two languages, so the
  columns stay typed and map one-to-one onto the side-by-side admin forms. The API returns already-localized text.
- **Enums** are stored as `VARCHAR` + `CHECK` constraints (portable and easy to migrate).
- **Money** is stored as integer so'm (`payments.amount`).
- **Invariants enforced by the database:** one pending payment per user (partial unique index), one active
  grant per user and scope, one funnel event per user and step, unique `(user, exercise)` progress.
- **`funnel_events`** feeds the dashboard funnel: start → app open → paywall → receipt → paid.
- **`support_messages`** maps a forwarded admin-chat message back to the user, so admins answer by replying.

## Authentication

```mermaid
sequenceDiagram
  participant MA as Mini App
  participant API
  MA->>API: POST /api/v1/auth/telegram {init_data}
  API->>API: HMAC-SHA256 check (key = HMAC("WebAppData", bot token)), auth_date ≤ 24 h
  API->>API: upsert user, funnel "app_open"
  API-->>MA: JWT (15 min) + profile
  MA->>API: Authorization: Bearer … (auto re-auth on 401)
```

- Every locked resource is checked on the server (`AccessService` + `progression.evaluate`). The client
  only renders the states it receives.
- **Web admin:** bcrypt passwords, server-side sessions in Redis (`HttpOnly`, `Secure`, `SameSite=Strict`,
  path `/admin`, 12 h sliding), a CSRF token on every POST, login rate limiting per IP and per user,
  optional TOTP, and roles (`moderator` < `admin` < `superadmin`).
- **Admin panel in Telegram:** `/panel` opens `/admin/tg` as a WebApp. Signed `initData` (HMAC, `auth_date`
  ≤ 1 h, hash usable once via Redis `SET NX`) replaces password and TOTP and creates the same session, with a
  `SameSite=None; Partitioned` cookie. Roles apply unchanged; every login is audited.
- **Bot admin:** `admin_users.tg_id`. `SUPERADMIN_IDS` are upserted as active superadmins on every start and
  cannot be demoted. The optional one-time `ADMIN_BOOTSTRAP_CODE` (`/admin <code>`) still works.
- **Webhook:** secret path and `X-Telegram-Bot-Api-Secret-Token`, both compared in constant time.

## Program progression

- **Free users:** only exercises with `is_free` (Week 1 · Day 1 · Exercise 1 of each program) are playable.
  Everything else is locked with reason `paywall`.
- **Paid users:** week N opens when week N-1 is complete. Inside an open week every day is open, and exercises
  unlock sequentially: the first one not done is `current`, later ones are `locked` with reason `sequence`.
- Completion: `POST /exercises/{id}/progress` with `watched_pct ≥ 90`, or `POST /exercises/{id}/complete`.
  The server rejects either for locked exercises.

## Payment flow

```mermaid
sequenceDiagram
  participant U as User
  participant MA as Mini App
  participant B as Bot
  participant S as PaymentService
  participant A as Admin (bot or web)
  U->>MA: Paywall → Payment (cards, steps, DEMO badge)
  MA->>B: deep link ?start=receipt
  U->>B: photo / PDF
  B->>S: submit_receipt (type, size, duplicate file id / perceptual hash, one pending)
  S-->>A: Notifier.new_receipt (photo + ✅/❌ to every bot admin)
  A->>S: approve / reject(reason)  [SELECT … FOR UPDATE, idempotent]
  S->>S: access_grant (lifetime), funnel "paid", audit_log
  S-->>U: "approved" / "rejected: reason"
  S-->>A: every admin message edited to the final state (bot and web stay in sync)
  MA->>MA: status polling turns green, content unlocks
```

`PaymentProvider` (`payments/base.py`) separates *how money is collected* from the shared state machine.
Phase 2 providers implement `checkout()` (redirect/invoice URL) and `handle_callback()` (verify and mark paid).
Status, grants, notifications and audit stay the same.

## Video pipeline

- Files live in `MEDIA_ROOT` (outside the repo and the web root), behind the `Storage` protocol (`LocalStorage`
  today, S3-compatible later).
- The API hands out `/media/v/{id}?u=&e=&s=` URLs: an HMAC over the resource, the viewer and the expiry, valid
  for 15 minutes. `FileResponse` serves full HTTP Range (206, multi-range, 416).
- **Admin upload:** 5 MB chunks with offset checks, then server-side `ffmpeg -c copy -movflags +faststart`
  (no re-encode), `ffprobe` metadata, a WebP poster and a SHA-256 checksum. The exercise is relinked atomically.
- **Placeholders:** `scripts/generate_placeholder_videos.py` renders a branded title card (Pillow) and animates
  it with ffmpeg (12 s, 720p, H.264 High, faststart). Uploading a real video replaces a placeholder; the
  generator never overwrites real uploads.

## Background jobs

- **Broadcasts:** segment (all / paid / unpaid / UZ / RU), about 25 msg/s, `RetryAfter` honoured,
  `Forbidden` marks the user as having blocked the bot. A cursor checkpoint makes the job resumable, it can
  be cancelled from the web admin, and a live progress report is edited in the admin's chat.
- **Reminders:** opt-in from the Mini App profile, local time plus weekdays, a 10-minute grace window,
  at most once per day.

## Errors and observability

- structlog: pretty console in development, JSON to journald in production, with a request id per HTTP request.
- Unhandled API and bot errors return a friendly localized message, and the traceback goes to the private
  admin chat (`ERROR_CHAT_ID` or the first superadmin), deduplicated for 5 minutes.
- `GET /api/health` checks the database and Redis.
