# SecureShield Insurance Marketplace architecture

> Short, stable view for people and agents. Source: the system design deck in `docs/input/`. Details and exact contracts: `docs/MAIN_PLAN.md` (§9 contracts, §10 tables, §11 flows, §12 guarantees, §12a AI features). Changes only through a `contract-change` PR approved by all three tracks.
> This build is the **simplest version that meets every MUST and SHOULD** (user override). Where we simplified the deck, §10 keeps the deck's production answer.

## 1. What the system does
- One portal from quote to claim for a fictional health insurance marketplace: quick quote, compare four plans, transparent premium, KYC sign-up, proposal with health declaration, sandbox payment, issued policy, my policies, free-look cancel, renewal, claims with a tracker.
- **One premium engine** prices every screen and the AI; money is integer rupees, Decimal inside, half up once.
- **Paid once, issued once:** idempotency key, row lock, unique proposal id, one transaction.
- **AI-A plan advisor:** reads free text, code filters, ranks and prices; the model only extracts the need and writes short reasons; never a number or a promise.
- **AI-B knowledge assistant:** answers only from approved, versioned documents filtered by audience, plan and the wording version in force; shows sources and confidence; says "not found" without calling the model when evidence is weak.

## 2. Big picture
```
  Browser: React 19 + Vite (customer pages, /staff/* pages, AI panel on every page)
        |
        | HTTPS (hosted) / HTTP (local), JSON, Bearer JWT
        v
  +--------------------------- api: one FastAPI app (modular monolith) ---------------------------+
  |  auth dependency: JWT + role | request id | error envelope | masking                           |
  |                                                                                               |
  |  identity (A)     pricing (A)        proposal (B)      policy + payment (B)    claims (C)      |
  |  KYC, login, OTP  ONE premium engine underwriting      pay once, issue once    tracker, rules  |
  |                                                                                               |
  |  advisor AI-A (B)            knowledge AI-B (C)                 agents AI-C (A, COULD)          |
  |        \                           |                                 /                         |
  |         +------------> ai_gateway (A): guards, kill switch, limits, LLM client, log <---------+ |
  |  platform (A): audit_log, inbox emails, admin AI switches and stats                            |
  +-----------+-----------------------------------------------+-----------------------------------+
              |                                               |
              v                                               v
  Postgres 16 + pgvector (all tables, 384-dim vectors)    LLM provider: fake (default) | Anthropic | down
  local disk: claim uploads, fastembed models             (small tier: claude-haiku-5-5, mid tier: claude-opus-5-5)
```

## 3. Components
| Component | Track | Data store | Job | Calls (sync) | If it is down |
|---|---|---|---|---|---|
| web (React) | A shell; B, C features | none | All pages | api | Nothing to show |
| api (FastAPI) | A | Postgres | Hosts every module | Postgres, LLM provider | Restart with one command |
| identity | A | users, customer_profiles, otp_codes | Register, KYC, login, OTP, roles | none | Nobody can log in; browsing and quotes still work |
| pricing | A | plans, rating tables, quotes | One engine, plans, compare, quotes | identity | No prices: journey blocked (core) |
| platform | A | audit_log, email_outbox, ai_switches | Audit, inbox, kill switch, AI stats | none | Business writes fail with their transaction (safe) |
| ai_gateway | A | ai_interactions | Guards, LLM calls, limits, log | LLM provider | AI shows fallback; journey works |
| proposal | B | proposals | Health declaration, underwriting | pricing, identity | No new proposals |
| policy | B | payments, policies | Pay once, issue once, my policies, cancel, renew | proposal, pricing, knowledge, claims | No payments; no half-issued policy (one transaction) |
| advisor (AI-A) | B | none (logs via gateway) | Shortlist from free text | pricing, proposal, ai_gateway | Link to compare page with filters |
| claims | C | claims, documents, rules | Raise, track, eligibility, staff decision | policy | No new claims |
| knowledge (AI-B) | C | documents, chunks, chat turns | Ingest, retrieve, answer | policy, ai_gateway | Top passages + customer care |
| agents (AI-C, COULD) | A | agent runs, actions | Propose, never decide | claims, knowledge, ai_gateway | Paused; staff work manually |

## 4. AI and LLM components
| Feature | Track | Model / provider | Input | Output (schema) | Grounding data | Fallback |
|---|---|---|---|---|---|---|
| AI-A extract need | B | small tier | masked free text, profile age and city | `ExtractedNeed` | plan catalog enums | compare page with the filters found |
| AI-A reasons | B | small tier | facts of shortlisted and excluded plans | `PlanReasons` | plan rows | code template reasons |
| AI-B answer | C | mid tier | masked question + top 4 chunks in `<doc>` tags | `GroundedAnswer` | `document_chunks` filtered in SQL | top passages + customer care |
| AI-C eligibility explain (COULD) | A | small tier | claim facts + passages | `AgentProposal` | claims rules, AI-B search | manual queue |
- **One LLM client** in `backend/app/ai_gateway/`: only file that imports the provider SDK; model ids from `.env`; timeout 8 s, max 400 output tokens; structured output validated with Pydantic, one retry, then fallback.
- **Fake provider is the default** (`LLM_PROVIDER=fake`): deterministic handlers per prompt, so tests, CI and a keyless demo all work. `down` simulates a timeout.
- **Prompts** are versioned Markdown files in `backend/prompts/<feature>/<name>.v<n>.md` with a header listing inputs and output schema.
- **Evals:** `make eval f=advisor` (20 cases), `make eval f=knowledge` (24 questions), gates in MAIN_PLAN §12a.8; fake in CI, real model before the demo.
- **Budget:** 10 AI calls a minute and 20,000 tokens a day per user; cost logged per request; AI answers under 10 s.

## 5. Access and security
- Roles in the JWT: CUSTOMER, CLAIMS_OFFICER, SENIOR_CLAIMS_MANAGER, UNDERWRITER, ADMIN. Public: plans, compare, quote preview, register, login. Customer: own quotes, proposals, payments, policies, claims, both assistants. Claims staff: claims queue and decisions within authority. Admin: AI switches and stats, knowledge documents (COULD).
- Sign-up always creates a CUSTOMER; staff accounts are seeded only.
- Ownership: customer id from the token in every query; others' records return 404; no token 401; wrong role 403.
- Passwords argon2; 5 failed logins lock 15 minutes; generic login error.
- PAN AES-GCM encrypted, masked ABCDE****F, keyed hash for duplicates; PAN, mobile and email masked in logs and before any AI call.
- Prompt-injection defences: input scoring and logging, chunks passed as data in tags, no tools for AI-A and AI-B, numbers and access decided by code, poisoned documents flagged at ingest, canary string in system prompts.

## 6. Data ownership
- One Postgres database; every table belongs to exactly one module (and one track). Modules never read another module's tables; they call its `public.py`. No foreign keys across modules.
- IDs: UUID primary keys; human refs (quote ref, policy number, claim number) for display and URLs.
- Money: integer rupees (`*_inr BIGINT`); Decimal inside calculations; ROUND_HALF_UP once.
- Time: UTC timestamps; business "today" from `DEMO_TODAY` (sample data assumes 25 Nov 2026).

| Data store | Owner track | Main tables |
|---|---|---|
| Postgres: identity | A | users, customer_profiles, otp_codes |
| Postgres: pricing | A | insurers, plans, rating_base, rating_factors, addons, pricing_config, quotes |
| Postgres: platform + AI | A | audit_log, email_outbox, ai_switches, ai_interactions |
| Postgres: agents (COULD) | A | agent_runs, agent_actions, agent_switches |
| Postgres: proposal | B | proposals, proposal_members |
| Postgres: policy | B | payments, policies, policy_members, cancellations |
| Postgres: claims | C | claims, claim_documents, claim_steps, waiting_rules, authority_limits |
| Postgres + pgvector: knowledge | C | knowledge_documents, document_chunks, chat_turns |
| Local disk | C | claim document files |

## 7. Events
| Topic | Key | Producer | Main consumers |
|---|---|---|---|
| (none in this build) | | | |
- No broker or outbox worker. The deck's events become rows written in the same transaction: `email_outbox` (quote saved, policy issued), `audit_log` (proposal, payment, policy, claim, decisions), `knowledge_documents` (document published). See MAIN_PLAN §9.4.

## 8. Key flows
- **Buy:** plans (engine) to compare to breakdown (engine) to register + KYC to save quote to proposal (re-price, underwriting, result shown) to pay (idempotent, lock, one transaction: payment + policy + audit + email) to my policies.
- **Claim:** raise on a policy in force on the admission date to tracker (Intimated) to upload documents (received / due) to eligibility rules (in force, waiting periods by frozen wording, non-payable items, sum insured) to staff queue to a person decides within authority.
- **AI-A:** input guard, extract (small LLM), validate (retry once), route by intent in code (guarantee, missing fields, not in catalog), filter and rank in code, price with the engine, reasons (small LLM), output guard, log.
- **AI-B:** input guard, resolve plan and date in code, SQL filter (audience, plan, version), vector top 10, rerank top 4, threshold 0.65 (below: not found, no LLM), answer (mid LLM), output guard, confidence by code, log.
- **Failure paths:** rejected payment: no policy, retry with a new key. AI slow, down, invalid or switched off: fallback content, journey unaffected.

## 9. Guarantees
| Guarantee | Mechanism |
|---|---|
| Same premium everywhere | One `pricing.public.price` function used by every screen, the quote, the proposal re-price and AI-A |
| Exact rounding | Decimal, ROUND_HALF_UP once to the rupee; integer rupees stored |
| Charged once, issued once | Idempotency key UNIQUE, `SELECT ... FOR UPDATE` on the proposal, `policies.proposal_id` UNIQUE, one transaction |
| Only accepted proposals pay | Payment checks status ACCEPTED, else 409 |
| Own data only | Customer id from token in every query; 404 otherwise |
| Right wording version | SQL on effective and superseded dates at cover start; frozen on the policy |
| Staff documents never reach customers | Audience filter in SQL before search |
| AI never invents numbers or promises | Code prices and ranks; output guard overwrites numbers and removes promise words |
| Claims decided by people | Rules propose; authority checked in code (officer up to 1,00,000) |
| Audit trail | `audit_log` row in the same transaction as every business change |

## 10. Deployment
- **Now (demo):** one machine, `docker compose up -d` (db, api, web) and `make reset` (schema + seed + knowledge ingest). Fits the demo and a small pilot.
- **Production answer from the deck (not built):** Caddy with HTTPS and 2 app copies + 1 spare (500 req/s design), optional AI pool for `/api/ai/*`; Redis for the price grid, LLM cache, rate limits and OTP; outbox tables + worker for email, PDF and indexing; MinIO / S3 for PDFs and claim files with signed URLs; managed Postgres with WAL archiving, nightly snapshots (30 days), standby and read replica; AI log partitioned monthly; Prometheus, Grafana, Loki and OpenTelemetry with AI cost dashboards; second LLM provider and a local Ollama model behind the same gateway with a circuit breaker; no sharding (about 55 GB a year fits one server).

## 11. Where decisions and changes are recorded
- Decisions: `docs/status/track-<x>.md`. Contract changes: MAIN_PLAN §9/§10/§12a and this file, same PR. History: commit messages (no CHANGELOG).
