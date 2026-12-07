# Track B status and decisions
<!-- Only Track B and Track B's agent sessions edit this file. Update it at every checkpoint and at the end of every task. -->

**Owner:** Kushal (TRACK_B_USER) · **Last updated:** 2026-12-07

## Done (on branch `b/pr1-advisor`, not merged yet)
- **AI-A plan advisor (PR 1):** `advisor/` schemas, rule parser (fake extractor), routing, ranking, guards, templates, service pipeline, router; prompts `extract_need.v2`, `write_reasons.v1`; Advisor tab in the AI panel with fallback card.
- **AI-A eval:** `make eval f=advisor` (20 hand-written cases, all gates PASS) and `python -m evals.advisor.dataset_eval` (all 1,494 dataset rows, every AI_EVALS 2.3 gate at 1.000 with the fake extractor).
- **Proposal + underwriting (PR 2):** `proposal/rules.py` (UW-2026.1), `POST/GET /api/proposals`, real `proposal.public` (`screen_need`, `get_accepted_proposal_for_update` with `SELECT ... FOR UPDATE`), COULD staff list and underwriter decision (guarded update).
- **Pay once, issue once:** `policy/service.py` per MAIN_PLAN 12.3 (Idempotency-Key, row lock, `proposal_id` UNIQUE, payment + policy + audit + email in one transaction), sandbox rules, `POL-HF-26-004581` from `policy_no_seq`.
- **Policies:** list, detail, status labels, renewal block, free-look cancel with refund, renewal quote; real `policy.public`; seed `data/seed/policies.yaml` (Neha Care Plus, Priya Family Shield; premiums from the engine).
- **Frontend:** Proposal, Payment, Payment result, My policies, Policy detail, Printable policy + health cards, Referred proposals (COULD).
- **Tests:** 381 Track B tests green (incl. 300 dataset underwriting rows; parallel double-click test 10 cases x 5 runs in a row).
- **CI:** `data` symlink step and the AI-A dataset eval on a 150-case sample.

## In progress
- Nothing. Next is PR 3 (AI-A on the real model) once Track A's anthropic provider is merged.

## Next
- PR 3: run `python -m evals.advisor.dataset_eval --split test --n 300 --provider anthropic`, tune prompts on the dev split only, write `docs/evidence/ai-a-advisor.md` metric table from the real run.
- Scenarios 8 to 11 and 13 to 15 scripts in `backend/scripts/scenarios/b/`.

## Blockers / needs from other tracks
- **Track A:** `tests/ai_gateway/test_ai_gateway_smoke.py::test_fake_provider_returns_registered_answer` sends the message `"x"` to the advisor fake and expects cover 1,000,000. The Phase 0 fake ignored its input; the real fake parses the message, so `"x"` gives no cover. Suggested fix (Track A's file): register a test-only handler in that test, e.g. `register_fake("test/echo", lambda v: {...})`, or send a real message such as `"Me 35, Pune, 10 lakh"`.
- **All tracks (contract-change PR):** MAIN_PLAN 12a.3 should list the extended `ExtractedNeed` (D-B-001) and the added response fields (D-B-002).

## Contract notes (what other tracks must know)
- `policy.public` now reads real rows. Priya's policy is `POL-HF-25-003108` (was the stub `POL-HF-25-001300`); plan ids are the dataset's (`OI-CP`, not `OR-CP`).
- `PolicyContext.status` is the display status (STARTS_ON, ACTIVE, GRACE, EXPIRED, CANCELLED).
- `proposal.public.screen_need` returns real notes (entry age, cover above 20 lakh, serious condition).
- `POST /api/proposals` response adds `quoteRef`, `planId`, `coverAmount` (used by the payment page).

## Decisions (append only, newest last; every decision by the person or the agent)

### D-B-001 · task B10 · by Kushal (agent)
- **Decision:** Extend `ExtractedNeed`: `cover` is any integer (code decides if offered), relation adds `parent`, priorities add `HIGHEST_CSR` and `ANY_ROOM`, intent adds `unsupported_product` and `out_of_scope`.
- **Why:** The dataset needs COVER_NOT_AVAILABLE (1 crore), FAMILY_NOT_SUPPORTED (parents), OUT_OF_SCOPE and NOT_IN_CATALOG for products; a Literal cover would make the model round "1 crore" to an offered value.
- **Alternatives:** Keep the Phase 0 schema and lose those modes.
- **Files:** `backend/app/advisor/schemas.py`
- **Affects other tracks:** contract text only (MAIN_PLAN 12a.3); no other module reads it.

### D-B-002 · task B10 · by Kushal (agent)
- **Decision:** Advisor response adds `message` (fixed texts for NO_GUARANTEE, NOT_IN_CATALOG, OUT_OF_SCOPE, NOT_RATED, entry age, fallback) and `planId` on `excludedPlans`. Over-budget plans carry flag `ABOVE_BUDGET` plus `aboveBudgetBy`.
- **Why:** The brief contract has no field for a non-question answer; additive only.
- **Alternatives:** Put answers in `clarifyingQuestion` (misleading).
- **Files:** `backend/app/advisor/schemas.py`
- **Affects other tracks:** contract text only.

### D-B-003 · task B11 · by Kushal (agent)
- **Decision:** Ranking follows the dataset's reference advisor: at most 3 plans in total (within budget by priority first, then above budget by premium); a co-pay plan is dropped when the priority is not LOW_PREMIUM/none and co-pay is not accepted; plans not offered at the cover are listed as excluded.
- **Why:** The eval's expected rankings come from that reference; it matches MAIN_PLAN 12a.3 step 5 in every brief example.
- **Alternatives:** "3 within budget plus 1 above" (MAIN_PLAN wording) would fail 1,494-row ranking checks.
- **Files:** `backend/app/advisor/ranking.py`

### D-B-004 · task B11 · by Kushal (agent)
- **Decision:** `annualPremium` is the engine's plan premium (before the online discount and add-ons), as in the brief (Family Shield 21,417); budget checks use the same number.
- **Why:** Brief and dataset both use it.
- **Files:** `backend/app/advisor/ranking.py`

### D-B-005 · task B11 · by Kushal (agent)
- **Decision:** The model writes only the recommendation reasons; excluded-plan "why" texts are written by code.
- **Why:** They are exact facts (co-pay %, waiting years, not offered), so plain code does it with no risk (AGENTS 3c).
- **Alternatives:** One model "why" per excluded plan (MAIN_PLAN 12a.3 step 7).
- **Files:** `backend/app/advisor/ranking.py`, `backend/prompts/advisor/write_reasons.v1.md`

### D-B-006 · task B12 · by Kushal (agent)
- **Decision:** The fake extractor is a rule-based parser (`advisor/parser.py`); the same parser builds the FALLBACK compare URL filters when the model is down. No recorded-fixture lookup.
- **Why:** AI_EVALS 2.3 asks for a rule-based fake; the fallback needs filters but has no model output to use.
- **Alternatives:** Fixture JSON keyed by input (TRACK_B 5.5): only covers recorded inputs.
- **Files:** `backend/app/advisor/parser.py`, `backend/app/advisor/fakes.py`, `backend/app/advisor/service.py`
- **Note:** The parser was tuned on the whole dataset, so its 100% is an offline baseline, not the product score. The real-model run on the held-out test split is the product score (PR 3).

### D-B-007 · task B10 · by Kushal (agent)
- **Decision:** Added `extract_need.v2.md` (full rules, enum lists, 3 examples, `<message>` tags, catalog names); v1 kept as it was.
- **Why:** AGENTS 3c: a changed prompt is a new version file.
- **Files:** `backend/prompts/advisor/`

### D-B-008 · task B10 · by Kushal (agent)
- **Decision:** Changed the Phase 0 advisor smoke test message from "Family of 3, Pune, 10 lakh, under 25000" to one with ages.
- **Why:** Without ages the correct answer is CLARIFY (scenario 15 rule); the old stub always answered RECOMMEND.
- **Files:** `backend/tests/advisor/test_advisor_smoke.py`

### D-B-009 · task B5 · by Kushal (agent)
- **Decision:** Free-look refund uses MAIN_PLAN 12.4: `days_in_force = (cancel - start) + 1`, risk = premium x days / 365.
- **Why:** Gives the brief's 638 / 22,658 for 5 Dec 2026. `free_look_cases.csv` counts one day fewer and divides by the term length, so its rows are not used as a test oracle.
- **Files:** `backend/app/policy/rules.py`

### D-B-010 · task B1 · by Kushal (agent)
- **Decision:** Underwrite before re-pricing, so a 70-year-old member is DECLINED (scenario 9) instead of NOT_RATED; a declined proposal stores the quote total. Dataset rows are tested except multi-condition rows and rows whose last treatment falls in the 5-year boundary year (our rule uses `sinceYear`, the dataset uses exact dates).
- **Why:** Scenario 9 expects DECLINED; year precision is what the API collects.
- **Files:** `backend/app/proposal/service.py`, `backend/tests/proposal/test_underwriting_rules.py`

### D-B-011 · task B2 · by Kushal (agent)
- **Decision:** Proposal members must match the quote's adult/child shape (son and daughter are interchangeable).
- **Why:** The saved quote response has no member list, and the price depends only on adults and children.
- **Files:** `backend/app/proposal/service.py`

### D-B-012 · task B3 · by Kushal (agent)
- **Decision:** Gateway refs come from a `gateway_ref_seq` sequence; Idempotency-Key must be a UUID (else 400); an existing key used by another customer counts as reuse (409).
- **Why:** Unique refs without a race; no guessing of other people's keys.
- **Files:** `backend/app/policy/models.py`, `backend/app/policy/router.py`, `backend/app/policy/service.py`

### D-B-013 · task B4 · by Kushal (agent)
- **Decision:** Seed policies compute the premium with the engine for the members' ages at the term start; Priya's nominee name is invented (synthetic).
- **Why:** Never type money (AGENTS 3.2).
- **Files:** `data/seed/policies.yaml`, `backend/app/policy/seed.py`

### D-B-014 · CI · by Kushal (agent)
- **Decision:** CI links `backend/data -> ../data` and runs the AI-A dataset eval on 150 stratified cases.
- **Why:** Code and tests read `data/` next to the app (docker-compose mounts it there); AI_EVALS 5 asks for a 10% sample in CI.
- **Files:** `.github/workflows/ci.yml`
