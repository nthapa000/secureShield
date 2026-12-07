# SecureShield Insurance Marketplace

Hackathon use case 2: buy health insurance online (quote, proposal, sandbox payment, policy), raise claims, and get help from two guarded AI assistants. Synthetic data only.

**Stack:** Python 3.12 + FastAPI, React 19 + Vite + TypeScript, Postgres 16 + pgvector. Plan: `docs/MAIN_PLAN.md`. Design: `docs/ARCHITECTURE.md`. Rules for people and coding agents: `AGENTS.md`.

## Run it
```bash
cp .env.example .env        # once; LLM_PROVIDER=fake needs no API key
docker compose up -d        # db :5432, api :8000, web :5173
make reset                  # create tables and seed
```
- API docs: http://localhost:8000/docs, web app: http://localhost:5173.
- Demo password for every demo account: `Demo@1234` (accounts listed in `AGENTS.md` section 6).
- On Windows run `make` from Git Bash.

## Everyday commands
| Command | What it does |
|---|---|
| `make test` / `make test m=pricing` | all backend tests / one module |
| `make lint`, `make fmt` | ruff, import-linter, eslint, prettier |
| `make eval f=advisor` | AI eval (fake model by default) |
| `make scenarios s=13` | brief scenarios against the running stack |
| `make schema` | write `db/schema.sql` |
| `make logs` | follow api logs (simulated OTP codes appear here) |

## Status
Phase 0 skeleton: every route returns stub data in its final shape, every page is a placeholder. Track owners replace their stubs task by task (see `docs/plan/TRACK_*.md`).
