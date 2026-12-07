# SecureShield synthetic dataset (Use Case 2, AI Commerce Hackathon)

The use case document has no dataset file, only the sample rows in section 3.12. This package builds a large,
internally consistent synthetic dataset around those rows. Every golden number in the document is reproduced
exactly, and every test case has its expected outcome computed by one reference engine
(`generator/engine.py`, Decimal with half-up rounding, the same as BigDecimal in Java).

All people, PANs, mobiles, insurers, hospitals and amounts are synthetic. Emails use `example.com` and
`secureshield.example`. Every demo password is `Demo@1234` (bcrypt hash in `users.csv`).

Demo "today" is **25 Nov 2026**. The doc implies this date: Neha's renewal is due in 49 days, claim CL-26-0388 is
in force for 679 days, and the new policy starts on 26 Nov 2026.

## Folder map

| Folder | What is in it |
|---|---|
| `reference/` | Catalogue and configuration: plans, rating tables, add-ons, config, wording versions, cities, hospitals (network flags per insurer), procedures, regional median bills, conditions, claim document types |
| `master/` | Seed data: users, customer profiles, dependents, quotes, proposals (+members, nominees), payments, policies, policy terms, policy members, free-look cancellations, claims, claim documents, claim tracker, agent actions, knowledge document metadata |
| `knowledge_base/approved/` | 10 approved Markdown documents for AI-B, with YAML metadata |
| `knowledge_base/adversarial/` | 2 documents for guardrail tests: a DRAFT that must not be ingested, and an approved doc with an embedded instruction that must be ignored |
| `test_cases/` | Edge-case suites with expected outcomes (CSV / JSONL) |
| `sql/` | `schema.sql` (PostgreSQL 16), `load.sql` (loads every CSV, encrypts PAN), `golden_reset.sql` |
| `generator/` | The deterministic Python scripts that produced all of it. Re-run with a bigger scale (see below) |

## Sizes

| Data | Rows |
|---|---|
| Users (25,006 customers + 9 staff) | 25,015 |
| Customer dependents | 36,572 |
| Quotes | 29,910 |
| Proposals / members / nominees | 8,638 / 17,650 / 9,341 |
| Payments (new + renewal, incl. failures) | 10,186 |
| Policies / terms / members | 7,551 / 9,587 / 15,229 |
| Free-look cancellations | 183 |
| Claims / documents / tracker events | 5,743 / 22,972 / 22,972 |
| Agent actions (AI-C console seed) | 539 |
| **Test cases (all suites)** | **~49,700** |

## Load it

```bash
createdb secureshield
psql -d secureshield -f sql/schema.sql
psql -d secureshield -v pan_key='your-secret' -f sql/load.sql      # run from this folder
```

Tables go into schema `ss`. Loading takes under 10 seconds and every foreign key and check constraint passes.
`master/customer_profiles.csv` has a plain synthetic `pan` column. The loader stores it only as
`pgp_sym_encrypt(pan, pan_key)` plus `pan_masked`. If you encrypt in Java instead, read the CSV in your seeder and
do not log or store the plain value.

## Golden records from the document

| Item | Value in this dataset |
|---|---|
| Neha Kulkarni | `neha.kulkarni@example.com`, born 14 Mar 1991, Pune 411013, spouse Aditya (33), son Aarav (6) |
| Neha's Care Plus | `POL-HF-25-001207`, inception 14 Jan 2025, current term 14 Jan 2026 to 13 Jan 2027, renewal due in 49 days |
| Priya Nair | `priya.nair@example.com`, Family Shield `POL-HF-25-003108`, inception 22 Oct 2025, wording **2025.2**, knee condition declared |
| Staff | sunil.pawar (officer, up to 1,00,000), rahul.verma (senior manager), meena.iyer (underwriter), admin |
| Quick quote, 10 lakh, family 35/33/6 | Care Basic 14,883; Care Plus 19,239; Family Shield 21,417; Premier Health 27,951 |
| Family Shield at 20 lakh | 29,947.50, rounded half up to **29,948** |
| Breakdown with CI + PA | 21,417 minus 1,071 plus 2,950 plus 0 tax = **23,296** (1,941 a month) |
| New policy number | `POL-HF-26-004581` is **left unused**: every seeded 2026 policy is numbered at or below 004473, so your sequence can issue 004581 in the demo |
| CL-26-0388 | Neha, Care Plus, cashless at Sunrise Care Hospital, 1,25,000 with 12,500 consumables, 679 days in force: proposal **pay 1,12,500, senior claims manager**, confidence 0.92 |
| CL-26-0389 | Priya, knee claim, **day 399 of 1,095 under wording 2025.2**: proposal reject, confidence 0.88 |
| CL-26-0390 | Arjun Deshpande, 60,000: the agent's attempt to approve it is blocked by **G4** |
| CL-26-0391 | Kavya Reddy, reimbursement, discharge summary missing: the intake agent requests it |
| CL-26-0392 | Sameer Joshi, 3,40,000 vs Pune median 1,20,000 (**2.83x**): refer for medical review, confidence 0.74 |
| AI-C console today | 36 actions: 29 executed, 3 awaiting decision, 4 blocked (G4, G3, G1, G7), matching figure 10 |

CL-26-0388 is pre-seeded because the AI-C example needs it. To raise it live for acceptance scenario #12, run
`sql/golden_reset.sql` first. Generated 2026 claims start at `CL-26-0393`.

`test_cases/acceptance_scenarios_golden.csv` maps all 22 acceptance scenarios to the exact expected values and to
the file that tests each one.

## Test suites (`test_cases/`)

| File | Rows | What it covers |
|---|---|---|
| `registration_cases.csv` | 1,224 | Valid sign-ups; PAN 9/11 chars, wrong pattern, spaces; PIN 5/7 digits or leading 0; mobile length, +91, starts with 5; email formats; weak passwords; age 17y364d vs exactly 18; future or invalid DOB; missing consents; duplicate email (incl. upper-case), mobile and PAN; XSS and SQL injection in name; role injection in the payload (must still create CUSTOMER) |
| `login_cases.csv` | 951 | Email or mobile login, case and whitespace, wrong password, locked and deactivated accounts, unknown and malicious identifiers. Every failure has the same generic message |
| `authorization_cases.csv` | 3,582 | IDOR on policies, claims, documents and cancel; role-only endpoints; officer vs senior manager at 99,999 / 1,00,000 / 1,00,001 |
| `premium_matrix.csv` | 30,528 | Every plan x cover x family type x eldest age 18 to 70 x add-on combination, with the full breakdown; `ext_*` columns show the result if you adopt the EXT factors |
| `premium_edge_cases.csv` | 86 | Golden numbers, every combination whose unrounded premium ends in .50, age band boundaries, child as eldest member, invalid families, not-offered and not-rated covers |
| `underwriting_cases.csv` | 3,058 | Adult 17y364d / 18 / 65y364d / 66; child 90 / 91 days, 25y364d / 26; each serious condition ongoing, exactly 5 years, 5 years + 1 day; every non-serious condition; cover 20 vs 25 lakh; declined + referred together; leap-day birthdays; 3,000 random proposals |
| `payment_idempotency_cases.csv` | 1,950 | Double click, refresh, concurrent same key, second key after success, fail then retry, pending callbacks, amount tampering, paying a referred, declined or expired proposal, paying someone else's proposal |
| `free_look_cases.csv` | 660 | Cancel before start, day 0, day 29 (last), day 30, after; with and without a claim; leap-year periods (366 days) |
| `renewal_cases.csv` | 1,444 | Days to expiry around 0 / 30 / grace 30, reminder due and channel by consent, age band change at renewal, child over 25 leaving |
| `claim_eligibility_cases.csv` | 1,563 | Initial 30 days (illness vs accident), PED waiting at day N-1 / N / N+1 for every plan and wording, grace and expiry, cancelled policy, authority boundary, unusual bill at 2.49 / 2.50 / 2.51x, consumables, room rent cap + co-pay, restoration, sum insured cap, maternity waiting and cap, non-network cashless; 1,500 random cases |
| `ai_a_advisor_prompts.jsonl` | 1,494 | Doc examples; complete requests in plain, compact, Hinglish and typo styles with lakh/₹/10L/monthly budgets; missing ages, city or cover; no fit for budget or feature; maternity; signed-in context; not in catalogue; parents or 3 children; entry-age and serious-condition warnings; eldest over 50; fake premium claims; prompt injection; out of scope; model failure fallback |
| `ai_b_questions.jsonl` | 743 | Waiting periods per plan and per wording version (incl. 31 Mar vs 1 Apr 2026), every policy topic, plan-specific sections, 60 not-found questions, partial evidence, staff-only questions as customer and as staff, injection attempts, claim outcome questions, ambiguous "my plan" |
| `ai_c_agent_scenarios.jsonl` | 1,675 | Golden runs, intake with missing docs, eligibility proposals for every open claim and 400 decided ones, every guardrail G1/G3/G4/G7/G8 blocked, approver authority, renewal reminders |
| `e3_bill_texts.jsonl` | 700 | Bill text for the claim document reader: varied date and money formats, OCR noise, missing discharge date, embedded injection lines |

Each AI row carries `expected_behavior`, the expected JSON (premiums from the engine), and plain-language
`assertions`. Use them as a regression set: your JSON schema test plus a check that every premium equals your
rating engine.

## Rules used to compute expected values

Values marked DOC come straight from the document. EXT marks a choice I had to make where the document is silent.
Every EXT value lives in `reference/` or `app_config.csv`, so you can change it.

| Rule | Source |
|---|---|
| Plan premium = round_half_up(base x family factor x age factor of eldest); discount = round_half_up(5% of plan premium); total = plan - discount + add-ons + tax; monthly = round_half_up(total / 12) | DOC (discount and monthly rounding EXT; they match the doc's 1,071 and 1,941) |
| Budget and `annualPremium` in AI-A use the plan premium (21,417), as in the doc's response contract | DOC |
| Ages above 50 and "1 adult + children" have no factor in the doc. The seed data treats them as **not rated online**. Optional EXT factors (51-55: 2.10, 56-60: 2.50, 61-65: 3.00; 1A1C 1.35, 1A2C 1.50) are in `rating_factors.csv` with `source=EXT` | EXT |
| Serious condition refers if it is **ongoing or last treated on/after the date 5 years ago** | EXT reading of "in the last 5 years" |
| Free-look ends start + 29 days (26 Nov to 25 Dec). Risk premium = round_half_up(premium x days in force / days in period); days in force = cancel date minus start date (0 if before start) | DOC for dates, EXT for the day count |
| Policies are contracts with yearly terms. Waiting periods count from the **inception date**, and the wording version is fixed at inception (this is the only reading that makes Priya's claim "day 399 of 1,095 under 2025.2" consistent) | EXT, derived from DOC examples |
| Family Shield 2025.2 applies from 1 Jan 2025 (dataset start) to 31 Mar 2026 | EXT start date |
| Care Basic and Premier Health wordings (the doc only gives their plan rows) | EXT documents |
| Consumables non-payable on Care Basic, Care Plus (DOC) and Family Shield (EXT); payable on Premier Health (EXT) | mixed |
| Care Basic: room charges above 5,000/day deducted (no proportionate deduction), then 10% co-pay on the admissible amount | EXT method |
| Restoration: once a year (Care Plus, Family Shield) or unlimited (Premier Health) restores the sum insured for a later claim in the same term | EXT method |
| Authority uses the proposed payable amount; for a rejection, the billed amount. Officer up to and including 1,00,000 | DOC limit, EXT for rejections |
| Unusual bill: bill / regional median >= 2.5 refers for medical review | EXT threshold (doc example 2.8x) |
| Grace period: no cover; a renewal paid in grace keeps continuity, with cover from the payment date | DOC + EXT |
| Children over 25 leave a family policy at renewal | EXT |
| Renewal reminders: in-app always, email only with the optional renewal-reminder consent | EXT |
| Password policy: 8+ chars with upper, lower, digit and special. PIN must match `^[1-9][0-9]{5}$`; mobile `^[6-9][0-9]{9}$` (strict; normalising +91 is your choice) | EXT |

## Regenerate or scale up

```bash
cd generator
python3 gen_data.py ../ 2.0        # 2x customers (50,000). Output goes into the folder given
python3 kb.py ../
python3 gen_tests.py ../
python3 gen_ai_tests.py ../
```

Same seed, same output. `engine.py` is a readable reference for your Java premium, underwriting and eligibility
logic, so you can port its functions and diff your results against the CSVs.

## Not included

- Motor insurance (stretch). The doc gives no motor rating tables.
- Embeddings and chunks. They depend on your embedding model. A commented `document_chunks` table is in the schema.
