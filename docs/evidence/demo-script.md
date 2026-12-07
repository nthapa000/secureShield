# Demo script (Track A parts)

Setup: `cp .env.example .env`, `docker compose up -d`, `make reset`. Demo password for all accounts: `Demo@1234`. Set `LLM_PROVIDER=fake` for a key-free demo, or `openai` or `groq` with `LLM_API_KEY` for a real model.

1. **Quote (scenarios 4 to 7).** Open http://localhost:5173, family of three (35, 33, 6), 10 lakh: Care Basic 14,883, Care Plus 19,239, Family Shield 21,417, Premier Health 27,951. Open Family Shield, switch to 20 lakh: 29,948 (rounded half up). Add critical illness and personal accident: 23,296, monthly 1,941.
2. **Compare (scenario 6).** Select up to three plans and open the 7-feature table.
3. **Register (scenarios 1 and 2).** A bad PAN or weak password shows plain errors; a valid registration masks the PAN (`ABCDE****F`). Five wrong passwords lock the account (423).
4. **Other customer (scenario 3).** Priya asking for Neha's quote gets 404.
5. **AI off (scenario 20).** Log in as `admin@secureshield.example`, open Admin AI, switch the advisor off: plans, compare and quotes still work. Switch it back on; the stats table shows today's requests, outcomes, guard hits, cost and latency.
6. **Agent proposes (scenario 21).** Log in as `rahul.verma@secureshield.example`, open the Agents console, run "Claim event" on CL-26-0388: intake checks documents, eligibility reads the policy, finds the non-payable clause, and proposes pay 1,12,500 for a senior manager, confidence 0.92. Nothing is paid.
7. **Authority.** Log in as `sunil.pawar@secureshield.example` (officer) and try to approve: 403. As Rahul, approve: it is applied once and a second click gives 409.
8. **Agent blocked (scenario 22).** Run "Demo: agent tries to approve" on CL-26-0390: the row is blocked with guardrail G4 and appears in "Blocked attempts".
9. **Pause (G8).** As admin pause all agents (`PUT /api/agents/switches/all`); any run is blocked with G8. Resume.
10. **Evidence.** `make eval f=agents` prints the 11 gates; the audit log is in `docs/evidence/agent-audit-log.md`.

AI-A (advisor) and AI-B (knowledge) steps are in the demo notes of Tracks B and C.
