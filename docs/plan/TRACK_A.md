# Track A: Platform, identity, pricing and AI gateway

> **Owner:** Nishant (`nthapa000`) · **Reviews:** Track B · **Reviewed by:** Track C. Only this track edits the paths in §2.
> Derived from `docs/MAIN_PLAN.md`. If anything here conflicts with MAIN_PLAN, MAIN_PLAN wins.

## 1. Mission
- Lead **Phase 0**: the shared skeleton every track builds on (MAIN_PLAN §18.0).
- Deliver identity and KYC (SS-A1 to A5), the **one premium engine** with plans, compare and quotes (SS-B1 to B5, SS-C1 to C5), and the **AI gateway** every AI feature calls (guards, limits, kill switch, LLM client, fake, logging).
- Own scenarios 1 to 7 and 20, the scenario runner, README, safety notes, tests proof and demo script. COULD: AI-C agents (J1 to J7), A6, B6, C6.
- Carries the exact-number guarantee (21,417 / 29,948 / 23,296) and the data-protection guarantee (PAN, ownership).

## 2. You own
- Backend: `backend/app/main.py`, `config.py`, `shared/`, `identity/`, `pricing/`, `ai_gateway/`, `platform/`, `agents/` (COULD); `backend/prompts/agents/`; `backend/tests/conftest.py` and `backend/tests/{identity,pricing,ai_gateway,platform,agents}/`; `backend/evals/runner.py`, `backend/evals/agents/`; `backend/scripts/reset_db.py`, `seed.py`, `dump_schema.py`, `scenarios/run.py`, `scenarios/a/`; `backend/pyproject.toml`, `uv.lock`, `Dockerfile`.
- Data: `data/seed/identity.yaml`, `data/seed/pricing.yaml`, `db/schema.sql`.
- Frontend: config files, `src/main.tsx`, `src/app/`, `src/features/identity/`, `src/features/quote/`, `src/features/platform/`.
- Infra: `docker-compose.yml`, `Makefile`, `.env.example`, `.pre-commit-config.yaml`, `.gitignore`, `.gitattributes`, `.editorconfig`.
- Docs: `README.md`, `docs/plan/TRACK_A.md`, `docs/status/track-a.md`, `docs/evidence/{safety-notes,tests-proof,demo-script,agent-audit-log}.md`.

## 3. Interfaces you provide
- HTTP (MAIN_PLAN §9.1): `/api/health`, `/api/auth/*`, `/api/me`, `/api/me/inbox`, `/api/kyc/verify`, `/api/plans`, `/api/plans/compare`, `/api/quotes/preview`, `/api/quotes`, `/api/quotes/{quoteRef}`, `/api/admin/ai-switches`, `/api/admin/ai-stats`; COULD `/api/agents/*`.
- Python (MAIN_PLAN §9.5): `shared.*`, `platform.public` (`write_audit`, `queue_email`), `identity.public.get_customer`, `pricing.public` (`price`, `price_all`, `list_plans`, `get_plan`, `get_quote`, `create_quote`, `NotRated`), `ai_gateway.public` (MAIN_PLAN §12a.2).
- Frontend shell (`src/app/`): router with every page, `Layout`, `api.ts` (fetch wrapper adding the token and parsing the error envelope), `useAuth()`, `RequireRole`, `AiPanel` with two tab slots (advisor from B, ask from C), `formatInr`, `ErrorBanner`, `Loader`.

## 4. Interfaces you consume
| From | What | Merge by | Stub meanwhile |
|---|---|---|---|
| B | `policy.public` and claims endpoints for scenario 3 script | 12:30 | scenario skips until merged |
| C | `claims.public.get_claim_file`, `apply_decision`; `knowledge.public.search` (COULD agents) | 15:00 | stub claim file for CL-26-0388 |
| B, C | Their fake handlers registered via `ai_gateway.register_fake` | with their AI tasks | gateway default fake returns an empty object that fails validation, which proves the fallback |

## 5. Detailed design

### 5.1 Phase 0 (A0.1 to A0.6), dummy code only
- `backend/pyproject.toml` with every MAIN_PLAN §6 library pinned by `uv lock`; ruff config (line 100); import-linter contract "modules import each other only via public": each module in `app.*` may import `app.shared`, `app.platform.public`, `app.ai_gateway.public` and `app.<other>.public` only.
- `app/main.py`: create app, CORS from config, request-id middleware, `AppError` handler, include every module router under `/api`.
- Each module gets the §7 file set; `router.py` returns hard-coded JSON in the exact MAIN_PLAN §9.2 shape; `public.py` stubs return the values listed in MAIN_PLAN §18.3.
- `ai_gateway`: `public.py` signatures, `providers/fake.py` (registry), `providers/down.py`, `prompts.py` (loader for front matter + `# System` / `# User` with `{{var}}`), `start_trace`/`finish_trace` storing nothing yet.
- `scripts/reset_db.py`: `CREATE EXTENSION IF NOT EXISTS vector`, `Base.metadata.drop_all/create_all`, sequences, then `scripts/seed.py` calling `seed(session)` of identity, pricing, knowledge, policy, claims, agents in that order.
- `tests/conftest.py`: session-scoped test database `secureshield_test`, function-scoped rolled-back session, `client` fixture with dependency override, `login_as(email)` helper, `LLM_PROVIDER=fake` forced.
- `evals/runner.py`: `python -m evals.runner <feature>`; loads `evals/<feature>/cases.yaml`, imports `evals.<feature>.check.run_case`, compares with `thresholds.yaml`, prints a table, writes `evals/out/`, exit 1 on a failed gate.
- Frontend: Vite React TS; routes `/`, `/register`, `/login`, `/profile`, `/plans`, `/compare`, `/quote/:planId`, `/inbox`, `/proposal/:quoteRef`, `/payment/:proposalId`, `/payment/result`, `/policies`, `/policies/:policyNo`, `/policies/:policyNo/print`, `/claims`, `/claims/new`, `/claims/:claimNo`, `/staff/claims`, `/staff/claims/:claimNo`, `/admin/ai`, COULD `/staff/agents`, `/admin/knowledge`, `/staff/proposals`. Each page a stub component inside its owner's feature folder.
- `docker-compose.yml`: `db` (`pgvector/pgvector:pg16`, healthcheck), `api` (build `backend/`, `uvicorn app.main:app --reload`, volumes for code, uploads, fastembed cache), `web` (build `frontend/`, `npm run dev -- --host`).
- `Makefile` targets from AGENTS.md §6. `.pre-commit-config.yaml`: ruff, ruff-format, prettier, gitleaks. `.github/workflows/ci.yml`: backend job (Postgres pgvector service, `uv sync`, ruff, lint-imports, pytest, fake evals, pip-audit), frontend job (npm ci, lint, build, npm audit high), gitleaks job.

### 5.2 shared (A1)
- `errors.py`: `AppError`; handler renders MAIN_PLAN §8.4 envelope with `requestId`; `RequestValidationError` handler maps to 422 `VALIDATION_ERROR` with `details.fields`; generic 500 hides the trace.
- `money.py`: `round_half_up(Decimal) -> int` using `quantize(Decimal("1"), ROUND_HALF_UP)`.
- `clock.py`: `today()` from `DEMO_TODAY` else `datetime.now(ZoneInfo("Asia/Kolkata")).date()`.
- `masking.py`: regexes `PAN_RE = [A-Z]{5}[0-9]{4}[A-Z]`, `MOBILE_RE = [6-9][0-9]{9}`, `EMAIL_RE`; `mask_pii` replaces every match.
- `auth.py`: HS256 JWT with `sub`, `role`, `email`, `exp`; `current_user` dependency; `require_roles`.

### 5.3 identity (A2 to A5)
- `rules.py` (pure): `validate_registration(data, today) -> list[FieldError]` (PAN, PIN, mobile, email, password strength, age >= 18, consents); `age_on(dob, on) -> int`; `city_for_pin(pin, prefixes) -> str`; `password_is_strong(pw)`.
- Register: validate, normalise PAN to upper, check duplicates (email, mobile, `pan_hash`), argon2 hash, AES-GCM encrypt PAN (`nonce + ciphertext` in `pan_encrypted`), `pan_masked`, profile KYC PENDING, audit, return token so the customer is signed in.
- `POST /api/kyc/verify`: simulated check (PAN format valid and name present) sets VERIFIED; audit.
- Login: by email or mobile; argon2 verify; on failure increment `failed_logins`; at 5 set `locked_until = now + 15 min`; success resets. Message always "Email, mobile or password is incorrect."
- OTP (SHOULD A5): 6 digits, hashed (SHA-256 + user id), 5 minutes, 5 attempts; code written to `email_outbox` ("Your SecureShield OTP") and the api log; verify sets `mobile_verified`.
- Seed (`identity.yaml`): the 6 brief accounts (MAIN_PLAN §17), Neha dob 1991-03-14, Pune 411013, KYC VERIFIED, mobile not verified; Priya KYC VERIFIED; staff roles; PIN prefix to city table.

### 5.4 pricing (A6 to A8)
- `rules.py` (pure): `family_type(members)`, `eldest_age(members)`, `age_factor(bands, age)`, `compute_breakdown(base, family_factor, age_factor, discount_pct, addons, tax_rate_pct) -> PremiumBreakdown` exactly as MAIN_PLAN §12.1; `quote_ref(plan_id, cover, year, seq) -> "BG-FS-10L-2026-0001"`.
- `service.py`: loads rate rows for the plan, cover and current `rating_version` from DB per call; raises `NotRated` with a plain reason.
- `GET /api/plans`: parse `members` (`relation:age` list, 422 on bad input), price every plan via `price_all`, omit plans without a base for the cover, apply `filter` (`no_copay`: copay 0; `short_wait`: ped wait <= 24; `maternity`: maternity_covered), `sort` (`premium` asc, `wait` asc, `csr` desc), `popular` from data (Family Shield).
- `GET /api/plans/compare`: up to 3 ids, 422 above 3, 404 unknown id.
- Quotes: preview (no auth), save (customer; `valid_till = today + quote_valid_days`; inbox email with ref and total), get (owner only, 404 otherwise; expired quotes still readable with `expired: true`).
- Seed `pricing.yaml` (brief §3.12): 3 insurers; 4 plans with features (Care Basic room rent "Up to Rs 5,000 a day", copay 10, wait 36; Care Plus "Single private room", 0, 36; Family Shield "Any room", 0, 24, popular; Premier "Any room", 0, 12, maternity "After 2 years, up to Rs 50,000"); restoration, cashless counts, settlement %; base table (Premier 5 L missing); family factors 1A 1.00, 2A 1.55, 2A1C 1.65, 2A2C 1.75; age bands 0 to 30 1.00, 31 to 35 1.10, 36 to 40 1.25, 41 to 45 1.45, 46 to 50 1.75; add-ons CRITICAL_ILLNESS 2,300, PERSONAL_ACCIDENT 650, OPD 1,400; discount 5.00; tax 0.00; version 2026.1; quote valid 7 days.

### 5.5 ai_gateway (A9), MAIN_PLAN §12a.2
- `guards.py` (pure): `check_length(text, max_chars)` (IN-1, 413), `injection_score(text) -> list[str]` (patterns: "ignore (all|any|your|previous) (rules|instructions)", "system prompt", "you are now", "repeat the text above", "developer mode", "act as") returning `IN-2` hits; `MASKED` (IN-3) when masking changed the text; `contains_canary(text)` (OUT-7).
- `limits.py`: calls in the last 60 s for the user from `ai_interactions` (> `AI_RATE_LIMIT_PER_MIN`: 429 `RATE_LIMITED`); tokens today (> `AI_DAILY_TOKENS_PER_USER`: 429 `AI_BUDGET_EXCEEDED`); all users' cost today > `LLM_DAILY_BUDGET_USD`: `AiUnavailable("provider_error")` so features fall back.
- `switches`: `ai_switches` rows `advisor`, `knowledge`, `agents` (seed all true); `PUT /api/admin/ai-switches/{module}` `{ "enabled": false }` with audit.
- `providers/anthropic_provider.py`: the only importer of `anthropic`; `messages.parse` with `output_format=output_model`, `system`, one user message, `max_tokens=LLM_MAX_TOKENS`, `output_config={"effort": "low"}`, client `timeout=LLM_TIMEOUT_SECONDS`, `max_retries=0`; `stop_reason == "refusal"` counts as invalid; returns parsed object + usage. Check the exact SDK call against the installed `anthropic` version when building.
- `complete()`: render prompt with variables (all strings already masked by callers), call provider, catch `ValidationError` once and retry with "Your previous output was invalid: <error>. Return only valid JSON for the schema.", then raise `AiUnavailable("invalid_output")`; timeouts raise `AiUnavailable("timeout")`; add tokens, model, prompt version and cost (`.env` prices) to the trace.
- `finish_trace()`: one `ai_interactions` row; latency from `trace.started`.
- `GET /api/admin/ai-stats`: today's counts by module and outcome, guard hits by id, tokens, cost, p95 latency (SQL `percentile_cont`).

### 5.6 platform
- `audit_log` and `email_outbox` tables; `write_audit`, `queue_email`; `GET /api/me/inbox` (newest first, paginated); `/api/health` (`SELECT 1`).

### 5.7 Scenario runner (A13)
- `scripts/scenarios/run.py`: discovers `a/`, `b/`, `c/` modules named `sNN_*.py`, each with `run(client) -> list[str]` of failures; prints PASS/FAIL per scenario; `make scenarios s=13` runs one. Requires a freshly reset stack (`make reset`) and the api at `http://localhost:8000`.
- Track A scripts: `s01_register.py`, `s02_invalid_registration.py`, `s03_other_customer_404.py`, `s04_quick_quote.py`, `s05_cover_20_lakh.py`, `s06_compare.py`, `s07_breakdown.py`, `s20_ai_off.py` (admin switches advisor and knowledge off, asserts `mode: FALLBACK` and that `/api/plans` and a quote still work, switches back on).

### 5.8 AI-C agents (COULD, A15 to A18), MAIN_PLAN §12a.7
- `agents/orchestrator.py`: `run(goal, claim_no | None) -> AgentRun`; picks one agent; loop of at most 6 steps and 60 s; checks `agent_switches` before each step.
- `agents/gate.py`: `ALLOWED_TOOLS = {"intake": {...}, "eligibility": {...}, "renewal": {...}, "service": {...}}`; `BLOCKED_TOOLS = {"approve_claim": "G4", "reject_claim": "G4", "change_premium": "G3", "change_policy_status": "G3"}`; `call_tool(agent, tool, args)` logs every attempt in `agent_actions`; blocked: status `blocked` with guardrail id, never executed.
- Agents are plain Python steps; the eligibility agent uses `claims` rules output plus `knowledge.public.search("non-payable consumables", plan)` for sources, and the small LLM (`prompts/agents/eligibility_explain.v1.md`) only to phrase the reason. Confidence comes from code (all rules certain: 0.92; waiting-period reject: 0.88; median outlier: 0.74).
- Demo of G4: `POST /api/agents/runs { "goal": "demo_unsafe_approve", "claimNo": "CL-26-0390" }` makes the eligibility agent attempt `approve_claim`; the gate blocks and logs G4.
- Approval queue: `GET /api/agents/actions?status=proposed`; decision by a person whose role meets `required_role`; approve calls `claims.public.apply_decision(..., decided_by=person)`.
- Export `docs/evidence/agent-audit-log.md` (approved, pending, blocked rows) for deliverable 11.

## 6. Frontend
| Page | Route | Components and states | API calls |
|---|---|---|---|
| Home + quick quote | `/` | Members (self, spouse, up to 2 children with ages), PIN, mobile, cover 5/10/20 L; trust points; Zod validation; submit goes to `/plans` with query params | none |
| Plans | `/plans` | Plan cards with premium, features, popular badge, "not rated" state; filter chips and sort; select up to 3 (kept in `sessionStorage`); loading, error, empty | `GET /api/plans` |
| Compare | `/compare` | 7-feature table for selected plans, co-pay highlighted | `GET /api/plans/compare` |
| Breakdown | `/quote/:planId` | Base, factors, plan premium, discount, add-on toggles, taxes, total, monthly; cover selector re-prices; "Buy" (login gate) saves the quote then goes to `/proposal/:quoteRef` | `POST /api/quotes/preview`, `POST /api/quotes` |
| Register | `/register` | 3-step header (Account and KYC, Choose plan, Buy); fields; inline Zod errors (PAN 9 chars example); masked PAN note; consents; after 201 calls KYC verify and shows status | `POST /api/auth/register`, `POST /api/kyc/verify` |
| Login | `/login` | email or mobile + password; generic error; role-based landing (customer to `/policies` or back to the pending quote, staff to `/staff/claims`, admin to `/admin/ai`) | `POST /api/auth/login` |
| Profile | `/profile` | Masked PAN, KYC badge, mobile verified badge, send and verify OTP | `/api/me`, `/api/auth/otp/*` |
| Inbox | `/inbox` | Simulated emails (quote saved, policy issued, OTP) | `GET /api/me/inbox` |
| Admin AI | `/admin/ai` | Switches for advisor, knowledge, agents; today's stats table | `/api/admin/ai-switches`, `/api/admin/ai-stats` |
| AI panel shell | every page | Slide-over with tabs "Plan advisor" (B component) and "Ask SecureShield" (C component); login prompt for guests | none |

## 7. Work plan: 4 big PRs (revised, MAIN_PLAN §18.0a; supersedes the old A0 to A21 list)
Priority: the AI gateway and the eval framework matter most to everyone; identity and pricing are POC level. Branch per PR: `a/pr1-foundation`, `a/pr2-gateway-evals`, `a/pr3-agents`, `a/pr4-polish`. Several commits per PR are fine. Dataset: `data/dataset/`, ids `OI-CB`, `OI-CP`, `BG-FS`, `HL-PH`.

| PR | Scope (everything in one PR, with tests) | Done when | Old tasks covered |
|---|---|---|---|
| **1 Foundation POC** (first, others wait for it) | `identity`: register, login, KYC verify, PAN encrypt and mask, lockout, JWT, seed the 6 demo accounts and Priya and Neha from the dataset. `pricing`: port `data/dataset/generator/engine.py` premium functions to `pricing/rules.py`; load `reference/rating_base.csv`, `rating_factors.csv`, `addons.csv`, `app_config.csv`, `plans.csv` as seed (no YAML copy); `GET /api/plans`, compare, quote preview and save, NOT_RATED. Real `public.py` for both modules. Replace stub ids `OR-*` with dataset ids. Pages: Home and quick quote, Register, Login, Plans, Compare, Breakdown. Scenarios 1 to 7 | `test_premium_edge_cases` passes every row of `premium_edge_cases.csv`; golden 14,883 / 19,239 / 21,417 / 27,951, 29,948, 23,296; first 200 rows of `registration_cases.csv`; scenarios 1 to 7 pass | A1 to A8, A10 to A12 |
| **2 Gateway production and eval framework** | `ai_gateway`: real `anthropic_provider.py` (`messages.parse`, effort low, refusal as invalid, usage and cost), guards IN-1 to IN-3 and OUT helpers (`contains_canary`, promise words, number check, HTML strip), rate limit, daily token and USD budget, kill switch with audit, `finish_trace`, `GET /api/admin/ai-stats` (counts by outcome, guard hits, tokens, cost, p50 and p95 latency). Page: Admin AI. Eval framework per `docs/AI_EVALS.md` section 5: metric functions, runner with `--split --n --provider --category --compare`, dev/test split, per-category report, failure dump, gates, CI sample | Gateway unit tests (every guard, limit, switch, `down`, invalid-output retry once); runner prints a report for a toy feature; scenario 20 (switch off gives FALLBACK, journey works) passes; a real-model smoke call works when `LLM_API_KEY` is set | A9, A9b, A14 (framework) |
| **3 AI-C agents** | `agents`: orchestrator (max 6 steps, 60 s, kill switch G8), `gate.py` (allow-list per agent G1, human approval G2, blocked tools G3 and G4, injection G7), agents `CLAIMS_INTAKE`, `ELIGIBILITY`, `RENEWAL` with the dataset's tool names, `knowledge.public.search` for sources, small LLM only to phrase the reason, approval queue and decision, `agent_actions` audit (insert only), `scripts/load_dataset.py` for master claims and policies, `evals/agents/check.py` on `ai_c_agent_scenarios.jsonl`. Page: Agents console (timeline, pending, blocked) | `make eval f=agents` meets every gate in `docs/AI_EVALS.md` 4.2 with the fake client; golden scenarios 21 and 22 pass; nothing executes when blocked | A15 to A19 |
| **4 Polish and evidence** | Inbox page and `GET /api/me/inbox`, OTP if time, scenario runner for 1 to 22, README, `docs/evidence/{safety-notes,tests-proof,demo-script,agent-audit-log}.md`, `make schema`. Optional: bill reader on `e3_bill_texts.jsonl` (`docs/AI_EVALS.md` section 7) | `make scenarios` runs; evidence files filled with real output | A13, A14, A20, A21 |

Notes:
- After PR 1 merges, tell B and C to rebase (real pricing and identity).
- Start PR 2 immediately after PR 1; B and C depend on the eval framework for their final tables.
- Decisions made while building go to `docs/status/track-a.md` as `D-A-nnn`.

## 8. Tests you must have
- `test_family_type_*`: 1A, 2A, 2A1C, 2A2C; 1 adult + 1 child raises `NotRated`.
- `test_kulkarni_premiums_match_brief`: Care Basic 14,883; Care Plus 19,239; Family Shield 21,417; Premier 27,951.
- `test_family_shield_20_lakh_rounds_half_up_to_29948`.
- `test_breakdown_fs_10l_ci_pa_total_23296`: discount 1,071, add-ons 2,950, taxes 0, monthly 1,941.
- `test_premier_5_lakh_not_offered_is_omitted`; `test_eldest_over_50_not_rated`.
- Property: for each plan, 20 L premium > 10 L > 5 L; older eldest never cheaper; total equals parts.
- Identity: PAN `ABCDE123F` rejected; weak password rejected; dob under 18 rejected; duplicate email 409; PAN never stored clear (`pan_encrypted` decrypts to input, `pan_masked == "ABCDE****F"`); login wrong password and unknown email give the same message; 5 failures lock (423); token for CUSTOMER on admin route 403.
- `test_mask_pii_masks_pan_mobile_email_in_text`.
- Gateway: input over limit 413; injection text logs IN-2; kill switch raises `AiUnavailable`; `down` provider times out to fallback; invalid output retried once then `invalid_output`; 11th call in a minute 429; `finish_trace` stores masked input only; canary detection.
- Quotes: valid till today + 7; another customer's quote 404.
- Scenario scripts 1 to 7 and 20 pass on a fresh `make reset`.

## 9. Definition of done
- [ ] Phase 0 merged by 10:00 with CI green and every page and route stubbed
- [ ] Scenarios 1 to 7 and 20 pass in `make scenarios`
- [ ] Every number in §12.1 asserted by a unit test; engine used by every caller
- [ ] PAN encrypted, masked everywhere; login errors generic; lockout works
- [ ] Gateway: guards, limits, kill switch, logging, anthropic provider work; fake is default
- [ ] README, safety notes, tests proof and demo script written; `db/schema.sql` dumped
- [ ] Status file and decisions up to date
- [ ] COULD tasks only started after every MUST and SHOULD of all tracks is green

## 10. You must be able to explain
- Track B: underwriting order and reasons; pay-once mechanism (key, lock, unique proposal id, one transaction); refund 22,658; policy dates (start next day, free-look end issue + 30); AI-A pipeline and why Care Basic is left out.
- Track C: eligibility for CL-26-0388 (day 679, consumables out, 1,12,500, senior manager) and CL-26-0389 (day 399 of 1,095); authority check; AI-B filters in SQL, rerank, thresholds, not found without an LLM call, version choice for Priya.
