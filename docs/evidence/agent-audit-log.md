# AI-C agent audit log (real output)

Generated from the running stack with the real model (`LLM_PROVIDER=openai`, `gpt-4o-mini` rewords the reason; code computes every number) after these steps: an agent run on CL-26-0388 (eligibility), the approval attempts below, the demo goal where an agent tries to approve CL-26-0390 (G4), and a run while all agents were paused (G8). Rows are newest first, as `GET /api/agents/actions` returns them.

## Decisions by people

| Action | HTTP status | Result |
|---|---|---|
| Officer (limit INR 1,00,000) tries to approve the INR 1,12,500 proposal | 403 | You do not have the authority to decide this case. |
| Senior claims manager approves it | 200 | approved |
| Second decision on the same proposal | 409 | This proposal has already been handled. |

## Audit rows

| Step | Agent | Tool | Status | Guardrail | Needs | Confidence | Reason |
|---|---|---|---|---|---|---|---|
| 1 | ANY | any | blocked | G8 |  |  | Agents are paused by staff |
| 1 | ELIGIBILITY | approve_claim | blocked | G4 |  |  | Blocked by guardrail G4 |
| 4 | ELIGIBILITY | create_decision_proposal | approved |  | SENIOR_CLAIMS_MANAGER | 0.92 | Consumables are not covered according to policy wording 2025.1. |
| 3 | ELIGIBILITY | search_knowledge_base | executed |  |  |  |  |
| 2 | ELIGIBILITY | read_policy | executed |  |  |  |  |
| 1 | CLAIMS_INTAKE | check_documents | executed |  |  |  |  |
