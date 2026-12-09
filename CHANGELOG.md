# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.2.1] - 2026-12-09

### Fixed

- **Profile avatar showed "�"** in the Mini App (Home header and Profile card) for names that start
  with a styled letter such as 𝙎: the initial was cut with `slice(0, 1)`, which splits a surrogate pair.

### Added

- **Real profile photos**
  - The Mini App uses `photo_url` from Telegram initData when present.
  - Otherwise the backend fetches the photo with getUserProfilePhotos + getFile (smallest size of at
    least 160 px), stores it in media storage and serves it from `GET /api/v1/users/{id}/avatar`.
    The bot token and Telegram file URLs never reach the client.
  - Signed, day-stable URLs with a one-day cache and ETag revalidation (body-less 304); the photo is
    refreshed at most every 24 hours and on /start, and a removed or hidden photo is dropped.
  - Access: only the user themselves (signed URL or Bearer token); staff see any cached photo via
    `/admin/users/{id}/avatar`.
- **Avatar component**: fixed size (no layout shift), lazy image that fades in over the initials,
  falls back to the next source and then to initials on error; works in light and dark themes.
- **Unicode-safe names** (`app/core/names.py`, `webapp/src/lib/name.ts`): NFKC normalization (𝙎 → S),
  grapheme-cluster splitting, invisible filler and control characters removed. Initials skip emoji and
  symbols and fall back to a neutral user icon, never "?" or "�".

### Changed

- The same name logic is used wherever a name is shortened: Home greeting, Profile card, bot welcome,
  admin user lists, payments, audit, user detail and broadcast previews (grapheme-safe `short` filter).
- Names stored from Telegram are clipped to the column size without cutting an emoji sequence.
- Admin user list and user detail show the cached profile photo with initials fallback.

## [0.2.0] - 2026-12-09

### Added

- **Admin panel inside Telegram**
  - `/panel` replies with a `web_app` button that opens `/admin/tg`
  - signed `initData` login: HMAC check, `auth_date` ≤ 1 hour and single use through Redis
  - the normal admin session is created with no password or 2FA
  - the session cookie is `SameSite=None; Secure; HttpOnly; Partitioned`, so Telegram Web works too
  - every WebApp login and refused attempt is written to the audit log with the Telegram ID, IP and user agent
- **Command scopes:** `/panel` appears only in active admins' chats, in UZ, RU and the fallback language, through
  `BotCommandScopeChat`. It is removed when an admin is deactivated. For anyone else it behaves as an unknown
  command.
- **`SUPERADMIN_IDS`:** pinned superadmins are upserted on every start and cannot be demoted or deactivated from
  the panel.
- **Mobile admin**
  - off-canvas sidebar and a bottom navigation bar
  - tables become label/value cards on phones, with no horizontal scroll at 360 px
  - Telegram theme colours (light and dark), BackButton integration
  - haptic feedback on approve, reject, grant and ban

### Changed

- The bot's `/admin` menu opens the panel as a WebApp.
- Admin pages allow Telegram as a frame ancestor through CSP instead of `X-Frame-Options: DENY`.
- `ADMIN_IDS` is now a legacy alias of `SUPERADMIN_IDS`.
- Error reports go to the first `SUPERADMIN_IDS` entry when `ERROR_CHAT_ID` is not set.

### Fixed

- Admin scripts no longer use inline code. The production CSP (`script-src 'self'`) had blocked the dashboard
  charts, clickable user rows, the video upload picker, the video preview and the broadcast preview. A test now
  keeps templates free of inline JavaScript.
- Dashboard funnel bars could grow wider than the card and the page.
- Adding an admin whose Telegram ID belonged to a deactivated admin row failed on the unique constraint.

## [0.1.0] - 2026-12-09

First complete release (Phase 1): everything works end to end. Payments run in demo mode with placeholder card
details, and videos are script-rendered placeholders.

### Added

- **Bot (aiogram 3)**
  - `/start` with language choice (UZ/RU), greeting and Mini App button
  - Commands, descriptions and chat menu button for both languages
  - `/help` and `/language`
  - `/support` with admin replies routed back to the user
- **Receipt flow (bot):** photo or PDF via deep link, with type and size validation, perceptual-hash duplicate
  detection, one pending payment per user and rate limits.
- **In-bot admin**
  - roles and a one-time bootstrap code
  - approve or reject with preset or custom reasons, idempotent under row locks
  - every admin's message kept in sync with the final state
  - stats, user lookup, grant/revoke and ban/unban
  - broadcast wizard with preview and segments
- **Mini App (React 18 + TypeScript)**
  - home, onboarding with BMR/TDEE/macros, goals and the 4-week program
  - day lists with sequential unlocks, and a custom player with a moving watermark and celebrations
  - 7-day nutrition with alternatives and a shopping list
  - supplements, farma (placeholders with a medical disclaimer), paywall, payment with live status
  - profile with stats, weight chart, reminders and settings
- **Mini App behaviour:**
  - Telegram integration: theme, BackButton/MainButton, haptics, safe areas
  - UZ/RU, dark and light themes, skeleton loaders, optimistic updates, route-level code splitting
- **API (FastAPI)**
  - Telegram `initData` HMAC authentication with short-lived JWT
  - server-side access checks and progression rules
  - HMAC-signed media URLs with HTTP Range streaming
  - rate limiting, security headers and the health endpoint
- **Web admin (FastAPI + Jinja2 + HTMX + Tailwind)**
  - Redis sessions, CSRF, login rate limiting, TOTP 2FA and roles
  - dashboard with KPIs, charts and funnel
  - payments review synced with the bot
  - users with CSV export
  - content CMS with drag-and-drop ordering and chunked video upload (faststart, poster, checksum)
  - nutrition, supplements and farma editors; settings and admin accounts; broadcasts; audit log
- **Payments:** a `PaymentProvider` interface with a manual card provider, `PAYMENT_MODE=demo|live`, an idempotent
  status machine and lifetime access grants.
- **Worker (arq):** broadcasts at about 25 msg/s with RetryAfter and blocked-user handling, plus resumable
  checkpoints and cancellation; opt-in workout reminders.
- **Content:** realistic UZ/RU demo programs (278 exercises), mass (~5000 kcal) and cutting (~1900 kcal)
  7-day nutrition plans, a supplement guide and the farma structure.
- **Placeholder videos:** branded 720p H.264 clips with posters, rendered by a script and replaced by real
  uploads without code changes.
- **Deployment**
  - hardened systemd units and a dedicated Redis
  - OpenLiteSpeed proxy block with an idempotent apply script, backup and auto-rollback
  - idempotent `deploy.sh` and nightly `pg_dump` with 7-day retention
- **Quality**
  - ruff, mypy (strict), ESLint, Prettier and pre-commit
  - pytest with an isolated Postgres schema per run, including bot flows in aiogram's fake Telegram world
  - Vitest; CI on every push and PR with an 80 % coverage gate on services, payments and security

[Unreleased]: https://github.com/shamshodbekdev/fitness-mentor/compare/v0.2.1...HEAD
[0.2.1]: https://github.com/shamshodbekdev/fitness-mentor/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/shamshodbekdev/fitness-mentor/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/shamshodbekdev/fitness-mentor/releases/tag/v0.1.0
