# Track A status and decisions
<!-- Only Track A and Track A's agent sessions edit this file. Update it at every checkpoint and at the end of every task. -->

**Owner:** Nishant (nthapa000) · **Last updated:** 2026-12-07

## Done (merged)
- Phase 0 scaffold, plan and dataset import (on `main`).

## In progress
- PR 1 Foundation POC on branch `a/pr1-foundation`: identity, premium engine, plans, compare, quotes, minimal pages, scenarios 1 to 7. Code, 1295 tests, lint and scenarios are green; waiting for commit, rebase, push and review by Track C.

## Next
- PR 2: real AI gateway and eval framework. PR 3: AI-C agents. PR 4: polish and evidence (TRACK_A §7).

## Blockers / needs from other tracks
- Track B and C stubs still use the old plan id `OR-CP`; they must switch to the dataset ids (`OI-CB`, `OI-CP`, `BG-FS`, `HL-PH`).
- Need Kushal's and Gautam's GitHub usernames for CODEOWNERS.

## Contract notes (what other tracks must know)
- Plan ids are the dataset's: `OI-CB`, `OI-CP`, `BG-FS`, `HL-PH`. Premium comes only from `pricing.public.price`.
- Quote JSON is camelCase; amounts are integer rupees.

## Decisions (append only, newest last; every decision by the person or the agent)
### D-A-001 · task A1 · by Nishant (agent-assisted)
- **Decision:** Adopt the dataset's plan and insurer ids instead of the stub ids.
- **Why:** The dataset's reference engine and AI test sets use them.
- **Alternatives:** Map ids in code (extra complexity).
- **Files:** `backend/app/pricing/seed.py`, `docs/MAIN_PLAN.md` §8.2
- **Affects other tracks:** yes (stub ids in their modules)

### D-A-002 · task A1 · by Nishant (agent-assisted)
- **Decision:** Demo accounts are seeded from `data/seed/identity.yaml`; the EXT factors of the dataset are ignored.
- **Why:** Keeps seed data in one file per track; the brief's numbers need only the base, family and age factors.
- **Alternatives:** Hard-coded accounts; implementing EXT factors (not required).
- **Files:** `backend/app/identity/seed.py`, `data/seed/identity.yaml`
- **Affects other tracks:** no

### D-A-003 · task A1 · by Nishant (agent-assisted)
- **Decision:** Login failure counter is committed before the 423/401 error is raised; lock after 5 failures for 15 minutes.
- **Why:** The request transaction rolls back on error, which would reset the counter.
- **Alternatives:** A separate table or in-memory counter.
- **Files:** `backend/app/identity/service.py`
- **Affects other tracks:** no

### D-A-004 · task A1 · by Nishant (agent-assisted)
- **Decision:** `MAX_PLAUSIBLE_AGE = 109` for date of birth validation.
- **Why:** The dataset marks age 110 as implausible.
- **Alternatives:** 120 (would accept dataset's invalid rows).
- **Files:** `backend/app/identity/rules.py`
- **Affects other tracks:** no

### D-A-005 · task A1 · by Nishant (agent-assisted)
- **Decision:** `quote_ref_seq` is a Postgres sequence attached to `Base.metadata`, so `reset` creates it.
- **Why:** Gap-free-enough human refs without a counter table.
- **Alternatives:** Random refs; max(id)+1 (racy).
- **Files:** `backend/app/pricing/models.py`
- **Affects other tracks:** no
