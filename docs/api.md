# Mini App API (v1)

Base path `/api/v1`. Every endpoint except `/auth/telegram` requires `Authorization: Bearer <jwt>`.
Responses are already localized to the user's language. Errors are `{"error": "<code>"}` with a meaningful
status (`401 unauthorized|token_invalid|init_data_invalid`, `403 banned|paywall|sequence|week`, `404 *_not_found`,
`409 already_pending|already_paid|duplicate_receipt`, `422 validation`, `429 rate_limited`).

In development, interactive OpenAPI docs are served at `/api/docs` (disabled in production).

## Auth and profile

| Method | Path | Description |
|---|---|---|
| POST | `/auth/telegram` | `{init_data}` → `{token, expires_in, me}`. Validates the HMAC and a 24 h max age. 30 req/min per IP |
| POST | `/auth/refresh` | New token for the current user |
| GET | `/me` | Profile, access flag, onboarding state, app name, payment mode, bot username, `avatar_url` (signed, or `null` when the user has no Telegram photo) |
| PATCH | `/me` | `{lang?: uz\|ru, theme?: system\|light\|dark}` |
| PUT | `/me/profile` | Onboarding: goal, sex, age, height, weight, activity, experience → BMR, TDEE, kcal, macros |
| GET | `/me/stats` | Workouts done, exercises done, streak, active days, progress per goal |
| GET / POST | `/me/weight-logs` | Weight history / upsert `{weight_kg, logged_on?}` (one per day) |
| DELETE | `/me/weight-logs/{id}` | Remove an entry |
| GET / PUT | `/me/reminders` | `{enabled, time: "HH:MM", days_mask}` (bit 0 = Monday) |
| GET | `/users/{id}/avatar` | The user's Telegram profile photo (JPEG) from our storage. Auth: the signed `avatar_url` from `/me` (usable in `<img>`) or a Bearer token of the same user; anyone else gets 403. Cached for a day; refreshed from Telegram at most every 24 h and on /start. 404 when there is no photo |

## Content and progress

| Method | Path | Description |
|---|---|---|
| GET | `/goals` | Goals with progress, and a `locked` flag for Farma |
| GET | `/goals/{slug}` | Sections (workout / nutrition / supplements) with lock state and progress |
| GET | `/programs/{slug}` | 4 weeks with `open`, `lock`, `done/total` |
| GET | `/programs/{slug}/weeks/{n}` | Days of a week |
| GET | `/programs/{slug}/weeks/{n}/days/{d}` | Exercises with `state` (`done`/`current`/`locked`), `lock`, poster |
| GET | `/exercises/{id}` | Detail, technique, prev/next and a signed `video` (403 if locked) |
| POST | `/exercises/{id}/progress` | `{watched_pct}`. Completes at ≥ 90 % |
| POST | `/exercises/{id}/complete` | Mark done. Returns `day_complete`, `week_complete`, `next_exercise_id` |
| GET | `/nutrition/{slug}` | 7-day plan with meals, items, totals and alternatives (day 1 only while locked) |
| GET | `/nutrition/{slug}/shopping-list` | Weekly totals per food (paid) |
| GET | `/supplements` | Generic supplement guide |
| GET | `/farma` | Sections × tiers. Bodies only for paid users |

## Payments and events

| Method | Path | Description |
|---|---|---|
| GET | `/paywall` | Price, old price, access flag, demo flag (records the `paywall` funnel step) |
| GET | `/payments/checkout` | Cards, note, receipt deep link, latest payment |
| GET | `/payments/status` | Latest payment or `null` (the Mini App polls it while pending) |
| POST | `/events` | `{step: app_open\|paywall}` |

## Outside `/api/v1`

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | `{"status":"ok","db":"ok","redis":"ok"}` or 503 |
| GET | `/media/v/{id}?u&e&s` | Signed video stream with HTTP Range |
| GET | `/media/p/{id}?u&e&s` | Signed poster |
| POST | `/tg/webhook/{secret}` | Telegram webhook (also checks the secret-token header) |
| GET | `/admin/tg` | Admin panel entry inside Telegram (loads `telegram-web-app.js`) |
| POST | `/admin/tg/auth` | `{"init_data": "…"}` → `{"redirect": "/admin/"}` plus session cookie; 403 `{"error": "denied" \| "expired"}`, 429 when rate limited |
| GET | `/admin/users/{id}/avatar` | Any user's cached Telegram photo, for staff (moderator and up); 404 when none is cached |
| * | `/admin/…` | Web admin (session cookie + CSRF) |
