# AGENTS.md: the single source of truth for every coding agent in this repo

> Claude Code reads `CLAUDE.md`, which only imports this file. Other agents (Antigravity, Codex, Cursor...) read this file directly. Change rules here, nowhere else, and only through a PR approved by all three tracks.

**Team:** three people, three mutually exclusive tracks. Track A: Nishant (`nthapa000`), platform, identity, pricing, AI gateway (and AI-C agents, COULD). Track B: Kushal (`TRACK_B_USER`), proposal, payment, policies, AI-A plan advisor. Track C: Gautam (`TRACK_C_USER`), claims, AI-B knowledge assistant.
**At the start of every session, ask "Which track is this session: A, B or C?" unless the user already said it.** All ownership rules below use that answer.

**Product:** SecureShield Insurance Marketplace (hackathon use case 2). **Stack:** Python 3.12 + FastAPI backend (user override of the brief's Java rule), React 19 + Vite + TypeScript frontend, Postgres 16 + pgvector. **Scope:** the simplest easy-to-understand version that meets every MUST and SHOULD; COULD items only after MUST and SHOULD are green (MAIN_PLAN §19).

Your job is to produce **correct, small, easy-to-understand** code for your user's track, one task at a time, and to keep the plan, the status file and the code in sync.

## 0. Hard rules (always; these win over everything below)
1. **Never commit, push or touch GitHub unless the user says so in that message.** Do not run `git commit`, `git push`, `gh pr create`, `gh pr merge`, `gh pr review` or `gh issue create` on your own. Prepare the command or message, show it, and stop. (`.claude/settings.json` makes these commands ask for approval.)
2. **No AI co-author.** Never add `Co-Authored-By: Claude ...`, "Generated with ...", an AI vendor email, or any AI attribution to commits, PR text, issues or review comments. The human who commits is the only author.
3. **Commit messages follow Conventional Commits** (§7): a typed subject and a short why. No `Signed-off-by` line. There is no CHANGELOG.md and no SECURITY.md: the history is the change log.
4. **Stay inside your track.** Edit only the paths your track owns (§2, `.github/CODEOWNERS`). Never edit another track's files, even to fix an obvious bug: tell the user and draft the issue text instead.
5. **Every decision is logged** in your track's `docs/status/track-<x>.md` under "Decisions" (ID `D-<track>-NNN`), including decisions the agent makes. A decision that affects another track or a contract (MAIN_PLAN §9, §10, §12a) becomes a contract-change PR (§2).
6. **Small comments everywhere.** One short comment line above every function, class and small logical block (5 to 10 lines) saying what it does and why. Comments, type hints and other conventions apply only to the lines you write or change; never add them to untouched code.
7. **Touch only the files and lines the current task needs.** No reformatting, renaming, quote-style changes or "while I'm here" fixes. If you notice unrelated dead code or a bug, mention it; do not delete or fix it in this task. **Tests first** (§3a). **Money is integer rupees; every premium comes from the one engine (`pricing.public.price`), rounded half up once.**
8. **Simple, conventional, readable code. Simplicity has priority whenever the simple version works correctly.**
   - **Simple first:** the simplest solution that is correct and meets the requirement. A plain, correct loop beats an elegant one-liner.
   - **Do not:** build a class hierarchy or design pattern where one function does the job; add config options, flags or parameters nobody asked for; add caching, extra validation, retries or notifications the task did not request; write a helper or abstraction used only once; add an LLM call where plain code does the job. Add complexity only when a real need appears, and log it as a decision.
   - **Follow the language's standard conventions** (§3b). **Meaningful names** (`plan_premium`, `days_in_force`, `required_authority`); no single letters except loop counters.
   - Someone who did not write it, or a judge, should follow any function in about 30 seconds: functions of about 30 lines at most, files under about 300 lines, at most 2 levels of nesting, early returns, no magic numbers (name each constant and say where it comes from).
9. **The design comes from the system design deck** (`docs/input/`), summarised in `docs/ARCHITECTURE.md`. MAIN_PLAN §4 lists every place where the deck and the brief differ and what we do (including the user's "simpler" overrides).

## 1. Read first (every new session)
1. Ask which track this session is (unless already said).
2. `docs/ARCHITECTURE.md`, then `docs/MAIN_PLAN.md` (contracts §9, data model §10, flows §11, guarantees §12, AI features §12a, deck vs brief §4, work division §18).
3. Your track's plan, `docs/plan/TRACK_<X>.md`, and all three status files `docs/status/track-*.md` (yours for your next task, the others for what changed).
4. Session-start check, summarised in five lines or fewer:
   ```bash
   git fetch origin --quiet
   git status -sb
   git log --oneline --decorate -10
   git log --oneline HEAD..origin/main
   ```
   If `main` moved, say what teammates merged and whether it touches your contracts, then propose `git rebase origin/main`.

## 2. Ownership and shared files
| Track | Owner | Paths this track may edit |
|---|---|---|
| A | Nishant (`nthapa000`) | `backend/app/main.py`, `backend/app/config.py`, `backend/app/shared/`, `backend/app/identity/`, `backend/app/pricing/`, `backend/app/ai_gateway/`, `backend/app/platform/`, `backend/app/agents/`, `backend/prompts/agents/`, `backend/tests/conftest.py`, `backend/tests/{identity,pricing,ai_gateway,platform,agents}/`, `backend/evals/runner.py`, `backend/evals/agents/`, `backend/scripts/reset_db.py`, `backend/scripts/seed.py`, `backend/scripts/dump_schema.py`, `backend/scripts/scenarios/run.py`, `backend/scripts/scenarios/a/`, `backend/pyproject.toml`, `backend/uv.lock`, `backend/Dockerfile`, `data/seed/identity.yaml`, `data/seed/pricing.yaml`, `db/`, `frontend/` config files (`package.json`, `package-lock.json`, `vite.config.ts`, `tsconfig*.json`, `eslint.config.js`, `index.html`, `Dockerfile`), `frontend/src/main.tsx`, `frontend/src/app/`, `frontend/src/features/{identity,quote,platform}/`, `docker-compose.yml`, `Makefile`, `.env.example`, `.pre-commit-config.yaml`, `.gitignore`, `.gitattributes`, `.editorconfig`, `README.md`, `docs/plan/TRACK_A.md`, `docs/status/track-a.md`, `docs/evidence/{safety-notes,tests-proof,demo-script,agent-audit-log}.md` |
| B | Kushal (`TRACK_B_USER`) | `backend/app/proposal/`, `backend/app/policy/`, `backend/app/advisor/`, `backend/prompts/advisor/`, `backend/tests/{proposal,policy,advisor}/`, `backend/tests/fixtures/llm/advisor/`, `backend/evals/advisor/`, `backend/scripts/scenarios/b/`, `data/seed/policies.yaml`, `frontend/src/features/{proposal,payment,policies,advisor}/`, `.github/workflows/`, `docs/plan/TRACK_B.md`, `docs/status/track-b.md`, `docs/evidence/ai-a-advisor.md` |
| C | Gautam (`TRACK_C_USER`) | `backend/app/claims/`, `backend/app/knowledge/`, `backend/prompts/knowledge/`, `backend/tests/{claims,knowledge}/`, `backend/tests/fixtures/llm/knowledge/`, `backend/evals/knowledge/`, `backend/scripts/scenarios/c/`, `data/seed/claims.yaml`, `data/seed/wording_rules.yaml`, `data/knowledge/`, `frontend/src/features/{claims,knowledge,staff}/`, `docs/plan/TRACK_C.md`, `docs/status/track-c.md`, `docs/evidence/ai-b-knowledge.md` |
| All three | every change needs all three | `AGENTS.md`, `CLAUDE.md`, `.claude/`, `.github/CODEOWNERS`, `.github/pull_request_template.md`, `.github/ISSUE_TEMPLATE/`, `docs/MAIN_PLAN.md`, `docs/ARCHITECTURE.md`, `docs/AI_USAGE.md` (each person edits only their own sections), `docs/input/` (read only) |
- Each path belongs to exactly one track. If a task seems to need another track's file, stop: the plan is wrong or a contract is missing. Tell the user.
- **Frozen shared files** (changed only through a `contract-change` PR by their owner track, approved by both others): `docker-compose.yml`, `Makefile`, `.env.example`, `.pre-commit-config.yaml`, `backend/pyproject.toml` + `uv.lock`, `frontend/package.json` + lockfile, `backend/app/main.py`, `backend/app/config.py`, `backend/app/shared/`, every module's `public.py` signatures, `backend/app/ai_gateway/public.py` (LLM client interface), `backend/tests/conftest.py`, `backend/scripts/seed.py`, `backend/evals/runner.py`, `frontend/src/app/`, `.github/workflows/ci.yml`, `AGENTS.md`, `CLAUDE.md`, `.claude/`, `docs/MAIN_PLAN.md`, `docs/ARCHITECTURE.md`.
- **Contract-change PR:** label `contract-change`, update MAIN_PLAN §9/§10/§12a (and ARCHITECTURE.md if the design changes) in the same PR, request both other tracks, add fields before renaming them, and log the decision.
- **New library:** only those in MAIN_PLAN §6. Anything else is a contract-change PR to Track A's dependency files.
- Until another track's interface is merged, use the stub or fake named in MAIN_PLAN §18.3. Never wait idle.

## 3. Non-negotiable engineering rules
1. **Brief restrictions:** synthetic data only (names and numbers from the brief or invented); payments, KYC and OTP are simulated; no real brand logos; no secrets in Git. AI must never invent premiums, plans, policy terms or coverage, never promise a claim, never decide a claim (brief §1.4, §3.9).
2. Never hard-code answers for the brief's sample cases. Tests may assert expected values (21,417; 23,296; 29,948; 22,658; 1,12,500); product code must compute them from seed data and rules.
3. Contracts in MAIN_PLAN §9, §10 and §12a are fixed: match paths, fields, codes, JSON casing (camelCase) and AI output schemas exactly.
4. **Module boundaries:** a module reads and writes only its own tables (MAIN_PLAN §10) and imports other modules only through their `public.py`. No foreign keys across modules. import-linter enforces it in CI.
5. **Correctness mechanisms:** pay with an `Idempotency-Key`, `SELECT ... FOR UPDATE` on the proposal, `policies.proposal_id` UNIQUE, payment + policy + audit in one transaction (MAIN_PLAN §12.3). State changes are `UPDATE ... WHERE status = :expected` with an allowed-moves table; wrong state returns 409.
6. **Money, time, IDs:** integer rupees (`*_inr`), `Decimal` inside calculations, `shared.money.round_half_up` once; no float anywhere. "Today" only from `shared.clock.today()` (`DEMO_TODAY`). UUID keys; human refs (quote ref, policy number, claim number) in URLs.
7. Business logic goes in pure functions in `rules.py` (no DB, no network) with unit tests; routers stay thin; services do the DB work.
8. Every external call (including every LLM call) has a timeout; retries only on idempotent calls. LLM: 8 s timeout, one retry only for invalid output.
9. Errors use the shared envelope `{error: {code, message, details, requestId}}` with plain-language messages and the codes in MAIN_PLAN §8.4. Another customer's record is 404, never 403.
10. Secrets never in Git; new variables go to `.env.example` (Track A, contract change) with safe dev values. Never log or send to the model a clear PAN, mobile, email, password or token: use `shared.masking`.
11. Avoid new libraries unless MAIN_PLAN §6 lists them.
12. **Riskiest modules** (use plan mode first): `pricing/rules.py`, `policy/service.py` (pay once), `claims/rules.py`, `shared/auth.py`, `ai_gateway/`, `advisor/`, `knowledge/`.

## 3a. Test loop (how every change is built)
1. Write the failing test first. Show it to the user before writing the code.
2. Write the smallest code that makes it pass. Run only the changed module's tests: `make test m=<module>` (runs `docker compose exec api uv run pytest -q -x --tb=short tests/<module>`).
3. Red? Read the short error, fix it, rerun. **At most 3 tries on the same failure**, then stop and report what you tried.
4. Never weaken, skip or delete a test to make it pass. If a test must change, say why and log it as a decision.
5. Test names say the behaviour, e.g. `test_family_shield_20_lakh_rounds_half_up_to_29948`.
6. Tests for concurrency, retries or duplicates must pass 5 runs in a row before a PR, because a race can pass once by luck.
7. AI features: unit tests use the **fake LLM client** (`LLM_PROVIDER=fake`, handlers in `<module>/fakes.py`, recorded responses in `backend/tests/fixtures/llm/<feature>/`), never a real API call; quality is checked by the feature's eval set (§3c).

## 3b. Coding conventions (per language)
- **Python:** PEP 8 and PEP 257 docstrings for public functions; type hints on every signature; `snake_case` functions and variables, `PascalCase` classes, `UPPER_CASE` constants; imports grouped (standard library, third party, local); f-strings; no wildcard imports; `ruff` for lint and format, line length 100. Sync FastAPI endpoints and sync SQLAlchemy 2 (`select()` style). Pydantic v2 models for every request and response, inheriting `shared.api_model.ApiModel` (camelCase JSON).
- **TypeScript / React:** ESLint + Prettier; `camelCase` variables and functions, `PascalCase` components and types, `useThing` hooks; function components; TanStack Query for server data; Zod schemas for forms mirroring the API rules; amounts shown only through `formatInr`; no `any` unless explained in a comment. Every page handles loading, error and empty states.
- **SQL:** lowercase `snake_case`, plural table names, explicit column lists (no `SELECT *` in product code), bound parameters only.
- **Prompts:** Markdown files, one per prompt and version (`<name>.v<n>.md`) under `backend/prompts/<feature>/`, with a YAML header listing `name`, `version`, `tier`, `inputs` and `output_schema`.
- **YAML seed data:** lowercase snake_case keys, one file per owner track (MAIN_PLAN §17).
- Conventions never beat simplicity: if a convention would make code harder to read, use the simpler readable form and note why in a comment.

## 3c. AI and LLM features (rules for building them)
- **Use a model only where the deck uses one** (MAIN_PLAN §12a): AI-A extraction and reasons, AI-B answer, AI-C explanations (COULD). Plain code wins whenever it does the job (ranking, pricing, filters, routing, confidence, "my plan", follow-up context).
- **The LLM never decides anything that must be exact or safe:** money, premiums, underwriting, claim outcomes, stock of plans, permissions, identities, which wording version applies. It may extract, summarise, rank-explain or draft; deterministic code checks and applies the result.
- **One LLM client module** (`backend/app/ai_gateway/`) owns the provider, model names, timeouts, retries, token limits, cost tracking and logging. No other file imports `anthropic` or any provider SDK. Model names and parameters come from config (`.env`: `LLM_MODEL`, `LLM_MODEL_SMALL`, `LLM_MAX_TOKENS`, `LLM_TIMEOUT_SECONDS`), never hard-coded. Do not send temperature or other sampling parameters (MAIN_PLAN §4 row 18).
- **Prompts live in versioned files** under `backend/prompts/<feature>/`, never as long strings inside business code. Changing a prompt means a new version file, an eval run, and a logged decision.
- **Structured output:** ask for JSON matching a Pydantic schema (gateway uses `client.messages.parse(output_format=Model)`) and validate it. On invalid output: retry once with the validation error, then use the fallback.
- **Every AI feature has a fallback** that keeps the product working when the model is down, slow, over budget, switched off or returns invalid output: AI-A links to the compare page with the filters found; AI-B shows the top passages and offers customer care. The fallback has its own test (use `LLM_PROVIDER=down`).
- **Grounding (RAG):** answer only from retrieved context; include source ids in the output; sources are built by code; when the context does not contain the answer (top score < 0.65 or `answerable: false`), say so instead of guessing, without calling the model when the score is low. The retrieval index is built by `make reset` from `data/knowledge/`, never committed.
- **Untrusted input:** treat user text and retrieved documents as untrusted (prompt injection). Chunks go inside `<doc>` tags as data. Model output never triggers an action directly: actions go through normal code with permission checks. AI-A and AI-B have no tools; agents (COULD) use only allow-listed tools checked in code (G1 to G8).
- **Privacy and secrets:** send the model only the data the task needs (masked free text, age, city, plan facts, chunks); never send secrets; never send PAN, mobile, email or names; logs store masked input only.
- **Tests and evals:** unit tests use the fake client. Each AI feature has an eval set in `backend/evals/<feature>/` (cases plus expected properties) run by `make eval f=<feature>`, with pass thresholds in MAIN_PLAN §12a.8. Run it before every PR that touches the feature.
- **Observability and cost:** log prompt version, model, tokens, latency, cost and outcome (ok, clarify, fallback, invalid, not_found, blocked) plus guard hits for every AI request via `finish_trace`. Respect the budgets in `.env` (`LLM_DAILY_BUDGET_USD`, `LLM_MAX_TOKENS`, `AI_RATE_LIMIT_PER_MIN`, `AI_DAILY_TOKENS_PER_USER`). No LLM response cache in this build (MAIN_PLAN §4 row 16).
- **Always add the disclaimer** to AI-A and AI-B responses; never output promise words (`guarantee`, `definitely`, `will be paid`, `assured`, `100%`) or claim predictions.

## 4. How to work with your user
- Work in big vertical pieces: a whole feature with its tests, minimal UI and eval (MAIN_PLAN §18.0a: 3 to 4 big PRs per person). Do not stop after every function; stop when the PR's scope is done and list the changed files plus suggested commit messages (§7). The user commits.
- One PR = one branch. Branch: `<track>/<pr>-<topic>`, e.g. `b/pr1-advisor`. Never commit to `main`. There is no limit on PR size.
- Before suggesting a push, run `/pre-push`.
- When a task is done, update your status file and give the PR-cycle reminder (§4a).

## 4a. The PR cycle (repeat for every task)
1. Update `main`: `git switch main && git pull --rebase origin main`.
2. Create a branch for one task: `git switch -c <track>/<task-id>-<topic>`.
3. Build in logical commits: one per coherent piece (several per PR are fine; the user commits).
4. Rebase on the latest `main`, run `/pre-push`, then push the branch and open a PR with the rotation reviewer (the user runs these, or tells you to).
5. The reviewer reviews within 15 minutes; CI must be green; then merge into `main`.
6. Go back to `main`, pull, and start the next task on a new branch. Deleting the merged branch is optional, but never keep working on it after its PR is merged.

**Reminder rule (agents must follow):** when every part of the current PR's scope is done and its tests and eval gates pass, or the user asks for something that belongs to a different PR, remind the user once to run steps 4 to 6 before starting anything new, for example: "This PR is ready (AI-A complete, tests and eval gates green). Next: rebase, `/pre-push`, push, PR to <reviewer>, merge, then start the next PR from an updated main." There is no line, commit or time threshold for PR size.

**Staying in sync with teammates:** fetch and rebase your branch on `origin/main` at the start of every session, after every teammate merge, and before every push:
```bash
git fetch origin
git switch <your-branch>
git rebase origin/main
```
Never let a branch live longer than a few hours. If a rebase conflicts in a file you do not own, stop and ask its owner.

## 4b. Trivial changes
- A typo, a comment, a one-line config value or a version bump may skip the assumptions, plan and approval steps and the test-first step.
- Still required: hard rules 1 to 4, touching only what is needed, and existing tests still passing.
- If the change touches logic or a prompt in any way, it is not trivial.

## 5. Reviews
- Every PR needs one approval from the rotation: **A reviews B, B reviews C, C reviews A**, using `/review-pr <n>` in the reviewer's own session, within 15 minutes.
- A `contract-change` PR needs both other tracks.
- Agents show review findings and post them only after their user says so. Never approve on anyone's behalf.

## 6. Commands
```bash
cp .env.example .env                 # once; fill LLM_API_KEY only for real-model runs
docker compose up -d                 # db (5432), api (8000), web (5173)
make reset                           # drop + create tables, seed all modules, ingest knowledge docs
make seed                            # seed again without dropping
make down                            # stop everything
make logs                            # follow api logs (simulated OTP codes appear here)
make test                            # all backend tests
make test m=pricing                  # one module's tests
make lint                            # ruff + import-linter + frontend eslint
make fmt                             # ruff format + prettier
make eval f=advisor                  # AI-A eval (fake by default; LLM_PROVIDER=anthropic for real)
make eval f=knowledge                # AI-B eval
make scenarios                       # brief scenarios 1 to 22 against the running stack
make scenarios s=13                  # one scenario
make schema                          # dump db/schema.sql (deliverable 5)
make web-build                       # frontend production build
```
- API http://localhost:8000 (docs at `/docs`), web http://localhost:5173, Postgres localhost:5432.
- Windows: run `make` from Git Bash (install make with `winget install GnuWin32.Make` or `choco install make`), or run the `docker compose exec api ...` commands shown in the Makefile directly.
- Demo accounts (password `Demo@1234`): `neha.kulkarni@example.com`, `priya.nair@example.com`, `sunil.pawar@secureshield.example` (claims officer), `rahul.verma@secureshield.example` (senior claims manager), `meena.iyer@secureshield.example` (underwriter), `admin@secureshield.example`.

## 7. Commit messages (Conventional Commits)
```
<type>(<scope>): <what changed, imperative, max 72 characters>

<why, in 1 to 3 short lines>
Major change: <one line; only when behaviour others will notice changes>

Closes #<issue>
```
- type: feat, fix, test, docs, refactor, perf, chore, ci, build. scope: the module, app or prompt (`pricing`, `policy`, `advisor`, `knowledge`, `web`, `prompts`).
- Lowercase imperative subject, no full stop. One logical change per commit.
- Required: the subject and a short why. Optional: `Major change:` (only when behaviour changes) and `Closes #<issue>`.
- The `Task <id>, by <Name>` line is **optional**. Do not require it, do not ask for it, do not flag it as missing in `/pre-push` or reviews, and leave it out of the commit messages you suggest.
- Never add `Signed-off-by`, `Co-Authored-By` or any AI attribution.
- Release notes: `git log --grep "Major change" --format="%h %an %s%n%b"`.

## 8. Slash commands available
`/sync` · `/start-task <task id or issue>` · `/pre-push` · `/review-pr <number>` · `/explain <path>`
