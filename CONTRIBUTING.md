# Contributing

## Setup

```bash
make install          # uv sync + npm ci
pre-commit install    # from backend venv: uv run pre-commit install
cp .env.example .env  # fill in local values
make migrate seed
```

Run locally with `make dev-api`, `make dev-bot`, `make dev-worker` and `make dev-web`.

## Workflow

- Branch from `main`: `feat/<topic>`, `fix/<topic>`, `chore/<topic>`.
- Commits follow [Conventional Commits](https://www.conventionalcommits.org/): `feat(bot): add receipt FSM`, `fix(api): reject stale initData`. Use the imperative mood and keep commits small and focused.
- `make check` must pass before you open a PR. CI runs the same checks.
- Model changes need an Alembic migration (`make revision m="..."`) that upgrades and downgrades cleanly.
- Every user-facing string goes into the UZ and RU locale files.

## Architecture rules

- Handlers and routes stay thin. Business logic lives in `app/services`, and database access only in `app/repositories`.
- `app/services` must not import aiogram or FastAPI.
- Every locked resource is checked on the server through `AccessService`.

## Never commit

`.env` files, tokens, keys, card numbers, receipts, user data or media files.
