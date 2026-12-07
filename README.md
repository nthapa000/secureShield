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

## Choose the AI model
`LLM_PROVIDER` in `.env`: `fake` (default, no key, used by tests and CI), `anthropic`, `openai` or `groq`. For a real model also set `LLM_API_KEY`, `LLM_MODEL` and `LLM_MODEL_SMALL` (for example `gpt-4o-mini` for both with `openai`), then `docker compose up -d --force-recreate api`. Never commit `.env`.

## Evals
`make eval f=agents` (AI-C), `make eval f=advisor`, `make eval f=knowledge`. For options use `python -m evals.runner <feature> --split dev|test|all --n 100 --provider fake|openai|groq|anthropic --compare <old json>`. Reports are written to `backend/evals/out/` (ignored by git). The full AI-C run (1,675 cases) needs four large dataset tables extracted into `data/dataset/master/` (see `docs/evidence/tests-proof.md`).

## Status
Track A is built: identity, pricing and quotes, the AI gateway (guards, limits, kill switches, stats, real providers), the eval framework, the AI-C agents with their gate and approval queue, the admin and inbox pages. Evidence is in `docs/evidence/` (safety notes, tests proof, demo script, agent audit log). AI-A (Track B) and AI-B (Track C) are built on the same gateway and eval framework; until their modules merge, their routes return stub data.
