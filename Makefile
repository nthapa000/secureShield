# Shortcuts for the stack (AGENTS.md section 6). On Windows run make from Git Bash.
.PHONY: up down logs reset seed test lint fmt eval scenarios schema web-build

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f api

reset:
	docker compose exec api python -m scripts.reset_db

seed:
	docker compose exec api python -m scripts.seed

# make test m=pricing runs one module; no m runs everything.
test:
	docker compose exec api uv run pytest -q -x --tb=short tests/$(m)

lint:
	docker compose exec api uv run ruff check .
	docker compose exec api uv run lint-imports
	docker compose exec web npm run lint

fmt:
	docker compose exec api uv run ruff format .
	docker compose exec web npm run fmt

# make eval f=advisor (fake model by default; LLM_PROVIDER=anthropic for the real one).
eval:
	docker compose exec api python -m evals.runner $(f)

# make scenarios runs 1 to 22; make scenarios s=13 runs one.
scenarios:
	docker compose exec api python -m scripts.scenarios.run $(s)

schema:
	docker compose exec api python -m scripts.dump_schema

web-build:
	docker compose exec web npm run build
