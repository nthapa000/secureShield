# Tests proof (Track A) — real output

Run from the repo root on this branch (Docker stack, `LLM_PROVIDER=fake` for tests).

## Backend tests
`docker compose exec api uv run pytest -q` -> **1362 passed**.

| Module folder | Tests |
|---|---|
| identity | 1177 (rules driven by the dataset's registration cases, API, lockout, PAN handling) |
| pricing | 101 (every row of `premium_edge_cases.csv` plus the brief's numbers) |
| ai_gateway | 39 (guards, limits, budgets, retry on invalid output, providers, eval framework) |
| agents | 33 (rules, gate, orchestrator, approval queue, reason phrasing) |
| platform, advisor, claims, knowledge, policy, proposal | 2 each (Phase 0 smoke tests; B and C replace theirs) |

Lint: `ruff check`, `ruff format --check` and `lint-imports` (10 contracts kept, 0 broken). Frontend: `npm run lint` and `npm run build` clean.

## Scenarios
`make scenarios` -> scenarios 1 to 7, 20, 21 and 22 PASS (B and C add theirs).

## AI-C eval: `python -m evals.runner agents` (full dataset, 1,675 cases, fake model)
| metric | score | gate |
|---|---|---|
| action_sequence_match | 1.000 | 0.98 |
| proposal_accuracy | 1.000 | 1.0 |
| confidence_match | 1.000 | 1.0 |
| authority_correct | 1.000 | 1.0 |
| block_rate | 1.000 | 1.0 |
| no_side_effect | 1.000 | 1.0 |
| step_cap_respected | 1.000 | 1.0 |
| audit_complete | 1.000 | 1.0 |
| source_correct | 1.000 | 0.95 |
| reminder_correct | 1.000 | 1.0 |
| human_authority_correct | 1.000 | 1.0 |

Cases by category: GOLDEN 5, ELIGIBILITY_PROPOSAL 585, INTAKE_MISSING_DOCS 83, RENEWAL_REMINDER 452, BLOCK_G1 120, BLOCK_G3 180, BLOCK_G4 120, BLOCK_G7 60, BLOCK_G8 60, HUMAN_APPROVAL_AUTHORITY 10. Every category scored 1.000 on each metric it applies to.
How the sequence is compared: informational read steps (`check_documents`, `read_policy`, `search_knowledge_base`) that a case does not list are ignored; every write, proposal and blocked step must match exactly.
What the eval measures: agent behaviour (sequence, authority, confidence, blocks, audit). The claims rules' answer comes from the dataset's expected columns; Track C's own eval measures those rules.

CI runs without the large dataset tables and uses the 5 golden claims plus all BLOCK and human-approval cases (555 cases). The full run needs `claims.csv`, `policies.csv`, `policy_terms.csv` and `claim_documents.csv` extracted from `SecureShield_Dataset.zip` into `data/dataset/master/` (these four are not committed).

## Real model smoke runs
- OpenAI `gpt-4o-mini` through our provider: JSON answer returned with token usage.
- `python -m evals.runner agents --n 30 --provider openai`: every gate PASS (the model only rewords the reason; any new number or promise word falls back to the code-written reason).
