# Security Policy

## Reporting a vulnerability

Please **do not** open a public issue. Email the maintainer at the address on the GitHub profile with:

- a description of the issue and its impact,
- steps to reproduce,
- affected version or commit.

You will get an acknowledgement within 72 hours. Please allow a reasonable time to fix the issue before any public disclosure.

## Scope and design notes

- Mini App requests are authenticated by validating Telegram `initData` (HMAC-SHA256, max age 24 h), which is exchanged for a short-lived JWT.
- Media is served only through short-lived HMAC-signed URLs tied to the user.
- The web admin uses bcrypt password hashes, `HttpOnly` + `Secure` + `SameSite=Strict` session cookies, CSRF tokens, login rate limiting and optional TOTP 2FA.
- The Telegram webhook checks both a secret path and the `X-Telegram-Bot-Api-Secret-Token` header.
- Secrets live only in `.env` (mode 600) and are never committed.
