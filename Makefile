.DEFAULT_GOAL := help
BACKEND := backend
WEBAPP := webapp
UV := cd $(BACKEND) && uv run

.PHONY: help install dev-api dev-bot dev-worker dev-web lint typecheck test cov fmt migrate revision seed videos superadmin build check

help: ## Show targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-12s\033[0m %s\n",$$1,$$2}'

install: ## Install backend and webapp dependencies
	cd $(BACKEND) && uv sync
	cd $(WEBAPP) && npm ci

dev-api: ## Run API (reload)
	$(UV) uvicorn app.main:create_app --factory --reload --host 127.0.0.1 --port 8010

dev-bot: ## Run bot in polling mode
	$(UV) python -m app.bot

dev-worker: ## Run background worker
	$(UV) arq app.worker.main.WorkerSettings

dev-web: ## Run Mini App dev server
	cd $(WEBAPP) && npm run dev

fmt: ## Format code
	$(UV) ruff format . && $(UV) ruff check --fix .
	cd $(WEBAPP) && npm run format

lint: ## Lint backend and webapp
	$(UV) ruff check . && $(UV) ruff format --check .
	cd $(WEBAPP) && npm run lint && npm run format:check

typecheck: ## Type-check backend and webapp
	$(UV) mypy app scripts
	cd $(WEBAPP) && npm run typecheck

test: ## Run all tests
	$(UV) pytest
	cd $(WEBAPP) && npm test

cov: ## Backend tests with coverage report (+ 80% gate on core logic)
	$(UV) pytest --cov --cov-report=term-missing
	$(UV) coverage report --include="app/services/*,app/payments/*,app/core/security.py" --fail-under=80

migrate: ## Apply DB migrations
	$(UV) alembic upgrade head

revision: ## Create migration: make revision m="message"
	$(UV) alembic revision --autogenerate -m "$(m)"

seed: ## Load demo content
	$(UV) python -m scripts.seed

videos: ## Generate placeholder videos
	$(UV) python -m scripts.generate_placeholder_videos

superadmin: ## Create or reset web admin: make superadmin u=<username>
	$(UV) python -m scripts.create_superadmin --username "$(u)"

build: ## Build the Mini App
	cd $(WEBAPP) && npm run build

check: lint typecheck test ## Lint, type check and test
