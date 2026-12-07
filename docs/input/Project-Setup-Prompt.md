# Setup prompt: turn a system design deck and a problem statement into a ready-to-build repo for a team of three

## How to use
- **One teammate** (the Phase 0 lead, Track A by default) opens Claude Code (or any coding agent) in an **empty folder** that will become the shared repo.
- Attach or place these inputs, then paste this whole prompt:
  1. **The system design deck** (PDF, slides, images or HTML). It is the main input.
  2. **The problem statement** and any supporting files (data pack, rules, judging criteria, transcripts).
  3. **The team line:** the three names, their GitHub usernames, and which track each person takes if already decided. Example: "A: Nishant (nthapa000), B: Priya (priya-s), C: Arjun (arjun-k)".
  4. Optional overrides, for example "7-hour hackathon", "backend must be Python", "LLM provider is OpenAI".
- The agent reads everything, writes the plan, the agent rules and the GitHub setup, and stops. It writes no product code.
- After that, the lead builds Phase 0 (§4) with the other two reviewing. Only then does each person clone the repo and start their own track.

## 0. Your role
- You are a senior engineer setting up a repo for **three people (tracks A, B and C)** who build the system in parallel, each with their own AI coding agent.
- The work is split into **three mutually exclusive tracks**: every folder, file, task, test and scenario belongs to exactly one track. Nobody needs to edit another track's files to finish their own work.
- The product **uses AI / LLM features**. Plan them as real components, with the same rigour as any other service (§5 of this prompt, MAIN_PLAN §12a, AGENTS.md §3c).
- The output is planning and setup files only, never product code. Never commit, push or touch GitHub; leave that to the user.

## 1. Read the inputs
- Read the whole deck: every slide, every diagram label, the speaker notes and the "why" slides.
- Read the whole problem statement and every supporting file: every page of every PDF, every sheet of every spreadsheet.
- Build two lists before writing anything:
  - **Deck facts:**
    - components, APIs, data stores and tables, events, flows
    - access rules, numbers (TTLs, limits, sizes), tech stack, scale estimates, data safety
    - **AI / LLM parts:** which features use a model, which model or provider, prompts, retrieval (RAG) sources, agents or tools, fallbacks, evaluation
    - decisions and their reasons
  - **Brief facts:**
    - mandatory capabilities (M1, M2...) with their "done means"
    - business rules, traps and scenarios, data quirks
    - required, allowed or forbidden technologies (including any limits on AI use), deliverables, scoring, time box, team size

## 2. Priority rule: the deck wins, but nothing mandatory is dropped silently
- **The system design deck has priority** for every design and implementation choice: services and boundaries, tech stack, data stores and tables, APIs, events, access model, AI features and models, numbers and simplifications. The team may have chosen a simpler or different implementation on purpose. Follow it.
- **The problem statement still decides what must exist.** Mandatory capabilities, disqualification rules, required deliverables and required or forbidden technology (including AI limits) cannot be removed or overridden by the deck.
- For every difference, write one row in MAIN_PLAN §4 ("Deck vs brief"):
  - **Deck is simpler or different, and the brief allows it:** follow the deck. Note "deck choice kept".
  - **Deck is silent on something the brief requires:** add the smallest addition that satisfies the brief, in the deck's style. Note "added to meet <M-id>".
  - **Deck contradicts a mandatory or disqualifying rule** (for example the deck uses an LLM where the brief forbids one, or drops a required feature): ask the user one short question if available. If not, keep the deck's design, add only the minimum the rule needs, and mark the row **NEEDS DECISION**.
  - **Demo-only simplifications** (for example one broker node locally instead of three, a small model locally instead of a hosted one): keep both the demo choice and the production answer from the deck.
- If the user's override line conflicts with either input, the override wins. Say so in §4.

## 3. What to create (the file set)
| Path | Kind | What it holds |
|---|---|---|
| `AGENTS.md` | template, filled | **Single source of truth for every coding agent** (Claude Code, Antigravity, Codex, Cursor...): hard rules, track ownership, coding standards, AI/LLM rules, test loop, PR cycle, commit format |
| `CLAUDE.md` | fixed | Imports AGENTS.md (`@AGENTS.md`) plus Claude-only notes |
| `.claude/settings.json` | fixed | No AI attribution; commit, push and GitHub writes ask first; `.env` unreadable |
| `.claude/commands/sync.md`, `start-task.md`, `pre-push.md`, `review-pr.md`, `explain.md` | fixed | Team slash commands |
| `.github/CODEOWNERS` | template, filled | Every path owned by exactly one track; shared docs need all three |
| `.github/pull_request_template.md`, `ISSUE_TEMPLATE/task.md`, `bug.md`, `config.yml` | fixed | GitHub templates |
| `docs/ARCHITECTURE.md` | template, filled from the deck | Short, stable architecture, including AI components |
| `docs/MAIN_PLAN.md` | template, filled | Single source of truth for the design: contracts, data model, flows, guarantees, AI features, tests, work division, timeline, team workflow, demo, viva |
| `docs/plan/TRACK_A.md`, `TRACK_B.md`, `TRACK_C.md` | template, filled | Each track's mission, owned paths, interfaces, detailed design, ordered task list, tests, definition of done |
| `docs/status/track-a.md`, `track-b.md`, `track-c.md` | fixed | Status and decision log, one per track, only its owner edits it |
| `docs/AI_USAGE.md` | fixed, only if the brief asks for disclosure of AI used while building | Where coding agents were used and how the output was checked |
| `.gitignore`, `.gitattributes`, `.editorconfig`, `.env.example` | fixed, then extend for the stack | Repo hygiene from minute one |
| empty folders with `.gitkeep` | from MAIN_PLAN §7 | The repo layout, no code |

- Place the inputs in `docs/input/`. Put a data pack in `data/` if there is one.
- AGENTS.md is the only rules file. Every other file points to "AGENTS.md §n", never to CLAUDE.md.

## 4. Phase 0: shared boilerplate before the work is split
- Do not split work between the three people until Phase 0 is merged into `main`. One person (the lead, Track A by default) builds it while the other two review, or all three pair on it. Target: about 45 to 60 minutes.
- Phase 0 contains dummy code only:
  - hygiene files: `.gitignore`, `.gitattributes`, `.editorconfig`, `.env.example` (created by this setup)
  - the full folder layout from MAIN_PLAN §7; every service or module with a minimal app that starts and answers a health check
  - dependency files and lockfiles for every service, linters, formatters and a pre-commit config
  - the run file (for example docker compose) with **every** service already registered; Makefile or scripts with every target as a stub
  - every API route and every frontend page registered as a stub returning fake data, so nobody edits the shared router later
  - **the LLM client module and a fake LLM client** (MAIN_PLAN §12a), so every track can build AI features against the fake without an API key
  - shared library interfaces (signatures and stubs) from MAIN_PLAN §9.5
  - CI running lint and tests on every PR; a README skeleton
- Why: all three start from the same base, nobody pushes junk (virtualenvs, `node_modules`, `.env`, model weights, data dumps), and shared files never become merge-conflict hotspots. After Phase 0, shared files are **frozen**: they change only through a contract-change PR by the file's owner track.
- Done when: a fresh clone starts everything with one command, every health check is green, the fake LLM answers, CI is green, and `git status` shows nothing unexpected.

## 5. How to split the work into three mutually exclusive tracks
- **Exactly three tracks: A, B and C.** Each is a vertical slice: its services, its data stores, its shared-library modules, its infra pieces, its frontend pages, its tests, its scenarios and its AI features.
- **Mutually exclusive means:**
  - every path in the repo has exactly one owner track (CODEOWNERS proves it); shared files are owned by one track and frozen after Phase 0
  - every task, test, scenario and AI feature belongs to exactly one track
  - no track needs to edit another track's files to finish its tasks; it uses the other track's **contract** (MAIN_PLAN §9) and a **stub or fake** until the real thing is merged
- **Balance by risk and points, not by line count.** Put the hardest correctness guarantee and the hardest AI feature in different tracks.
- **Default split when the deck gives no hint** (adapt to the system):
  - **Track A, Platform and Discovery:** repo and Phase 0, gateway and identity, browse or search, data loading, the shared LLM client and fake, retrieval (RAG) index if any, the scenario runner, README
  - **Track B, Core transaction:** the main money or business flow (for example cart, pricing, payments), its shared-library modules, CI
  - **Track C, Operations and Intelligence:** the downstream flow (for example orders, inventory, notifications), admin and dashboards, observability, the main AI feature if it is downstream
- **Interfaces between tracks** are listed in MAIN_PLAN §18.3, with who provides what, by when, and the stub to use meanwhile.

## 6. How to fill the templates
- **Depth.** MAIN_PLAN must let any agent build any task without asking:
  - exact endpoint paths, request and response shapes, error codes
  - event names and fields
  - every table with columns, keys and constraints
  - every business rule with a worked example from the brief
  - every AI feature with its prompt file, input, output schema, grounding data, fallback and evaluation set
- **Source of every fact:** the deck first, the brief second. Where neither says anything, pick the simplest option and log it in MAIN_PLAN §4 as "our default".
- **Tasks:** each track file lists its tasks in build order (`A1, A2...`), each 30 to 90 minutes, with a suggested commit subject. Every mandatory capability and every scenario in the brief maps to at least one task in exactly one track.
- **Writing rules for every file:** bullets, short sentences, plain words, tables where they help; no emojis and no double-hyphen dash.

## 7. Fixed files (copy exactly; the same for every project)

### `CLAUDE.md` (fixed)
~~~~~
@AGENTS.md

<!-- AGENTS.md is the single source of truth for every coding agent. Claude Code reads CLAUDE.md, so this file only imports it. Never put rules here that are not also in AGENTS.md; change AGENTS.md instead. -->

## Claude Code only
- Use plan mode first for any task that touches the riskiest modules named in AGENTS.md §3 and every AI/LLM feature (AGENTS.md §3c).
- If AGENTS.md and anything else disagree, AGENTS.md wins.
~~~~~

### `.gitignore` (fixed, then add stack-specific lines)
~~~~~
# Secrets and local config
.env
.env.*
!.env.example
*.pem
*.key
.claude/settings.local.json

# Python
__pycache__/
*.py[cod]
.venv/
venv/
env/
.pytest_cache/
.mypy_cache/
.ruff_cache/
.coverage
htmlcov/
*.egg-info/
dist/
build/

# Node and frontend
node_modules/
.next/
.vite/
coverage/
*.log
npm-debug.log*

# Java (if used)
target/
*.class
.gradle/

# Data, dumps and outputs (keep only small, intended fixtures)
*.sqlite
*.db
*.dump
data/raw/
data/out/
reports/out/

# AI / LLM artefacts (never commit weights, caches, vector stores or raw prompt logs)
*.gguf
*.safetensors
*.onnx
*.pt
*.pth
models/
.cache/
.huggingface/
vectorstore/
*.faiss
chroma/
llm_logs/
evals/out/

# IDE and OS
.vscode/
.idea/
*.swp
.DS_Store
Thumbs.db
~~~~~

### `.gitattributes` (fixed)
~~~~~
* text=auto eol=lf
*.sh text eol=lf
*.bat text eol=crlf
*.png binary
*.jpg binary
*.pdf binary
*.xlsx binary
~~~~~

### `.editorconfig` (fixed)
~~~~~
root = true

[*]
charset = utf-8
end_of_line = lf
insert_final_newline = true
trim_trailing_whitespace = true
indent_style = space
indent_size = 2

[*.py]
indent_size = 4
max_line_length = 100

[Makefile]
indent_style = tab
~~~~~

### `.env.example` (template)
~~~~~
# Copy to .env and fill real values. Never commit .env.
# One variable per line, sorted alphabetically, dev-safe defaults only.
# LLM settings: the fake client is the default so everyone can work without a key.
LLM_API_KEY=
LLM_DAILY_BUDGET_USD=2
LLM_MAX_TOKENS=800
LLM_MODEL=[model name from the deck]
LLM_PROVIDER=fake
LLM_TIMEOUT_SECONDS=20
[OTHER_VARIABLE]=[safe dev value]
~~~~~

### `.claude/settings.json` (fixed)
~~~~~
{
  "$schema": "https://json.schemastore.org/claude-code-settings.json",
  "attribution": { "commit": "", "pr": "" },
  "includeCoAuthoredBy": false,
  "permissions": {
    "ask": [
      "Bash(git commit *)",
      "Bash(git push *)",
      "Bash(gh pr create *)",
      "Bash(gh pr merge *)",
      "Bash(gh pr review *)",
      "Bash(gh issue create *)"
    ],
    "deny": [
      "Read(./.env)",
      "Read(./.env.*)"
    ]
  }
}
~~~~~

### `.claude/commands/sync.md` (fixed)
~~~~~
---
description: Team sync. Git state, what teammates merged, contract changes, rebase preview
---
Run a team sync for my track (ask me which track, A, B or C, if I have not said it this session).

1. Run:
   ```bash
   git fetch origin --quiet
   git status -sb
   git log --oneline --decorate -10
   git log --oneline HEAD..origin/main
   gh pr list --state open --json number,title,author,headRefName,reviewRequests 2>/dev/null
   ```
2. Read `docs/status/track-a.md`, `track-b.md` and `track-c.md`.
3. Report in a short table:
   - what each teammate merged since my branch started (from `HEAD..origin/main` and their status files)
   - open PRs, and which ones wait for **my** review (review rotation in AGENTS.md §5)
   - my next task in `docs/plan/TRACK_<my track>.md`, and any blocker or interface I am waiting for
4. If `docs/MAIN_PLAN.md` §9/§10/§12a, `docs/ARCHITECTURE.md` or a shared file changed on main, list the code in my track that may use old names, fields or prompts.
5. Preview whether `git rebase origin/main` would conflict (`git merge-tree $(git merge-base HEAD origin/main) HEAD origin/main | head -50`). If safe, propose the rebase command; never run destructive commands without asking.
6. Remind me to update my own status file if it is older than one hour.
Keep the whole answer under 30 lines.
~~~~~

### `.claude/commands/start-task.md` (fixed)
~~~~~
---
description: Start a task in my track. Branch, assumptions, small-step plan, then step 1 (test first)
argument-hint: <task id like B4, or GitHub issue number>
---
Start task **$ARGUMENTS**.

1. Find the task in `docs/plan/TRACK_<A|B|C>.md` (§5 design, §7 task list, §8 tests), or read the issue with `gh issue view $ARGUMENTS`. **Check it belongs to my track.** If it belongs to another track, stop and say so.
2. Re-read the related MAIN_PLAN sections (contracts §9, tables §10, flows §11, guarantees §12, AI features §12a) and `docs/ARCHITECTURE.md`.
3. Check dependencies: earlier tasks in my track are done (`docs/status/track-<x>.md`), and every interface I need from another track is merged or has a stub or fake (MAIN_PLAN §18.3). If not, name the stub I should use and continue, or stop if there is none.
4. Propose a branch `<track>/<task-id>-<topic>` from the latest `origin/main` (create it locally; branches are fine, commits are not).
5. Before any code, show me:
   - **Assumptions:** everything you are assuming about scope, files, contract fields, business rules and (for AI features) prompts, output schema and fallback. If the task can be read more than one way, list the readings and ask which one I mean.
   - **Simpler option:** if a simpler way meets the requirement (including "no LLM needed here"), say so.
   - **Plan:** 3 to 6 small steps. Each step = one commit (code + its test), under ~150 changed lines where possible, with its commit message (AGENTS.md §7) and a **"Verify:"** line (the test, eval, command or manual check that proves it works).
   Wait for my approval.
6. Build **step 1 only**, test first (AGENTS.md §3a): failing test, then code, then run the tests. Stop and show the changed files and the suggested commit message. **Do not commit**; wait for me before step 2.
7. Log every decision you made in `docs/status/track-<x>.md` under Decisions.
8. After each later step, check the PR-size signals in AGENTS.md §4a. When the branch is big enough for one small PR, stop and remind me to run the PR cycle before anything else.
Rules: only my track's paths (AGENTS.md §2), the domain rules in AGENTS.md §3, the AI rules in AGENTS.md §3c, pure domain functions, simple and readable code, one short comment above every function and small block, exact contract names, no commits or pushes unless I say so.
~~~~~

### `.claude/commands/pre-push.md` (fixed)
~~~~~
---
description: Checklist before pushing or opening a PR
---
Run the pre-push checklist on my current branch and report PASS/FAIL per item:

1. **Ownership:** `git diff --name-only origin/main...HEAD`. Every changed path belongs to my track (AGENTS.md §2, `.github/CODEOWNERS`). Any other path is a FAIL; frozen shared files only through a `contract-change` PR.
2. **Scope:** every changed line is needed by this task. Flag unrelated edits or reformatting.
3. **Lint:** the linters for each changed language (AGENTS.md §3b), plus the frontend build if the frontend changed.
4. **Tests:** the tests of each changed module. Tests were written first and none were weakened or deleted. Tests for concurrency, retries or duplicates passed 5 runs in a row.
5. **AI check** (if the diff touches an AI feature): prompts live in versioned prompt files; output is validated against its schema; a fallback exists and is tested; tests use the fake LLM client (no real API call); the eval for this feature passed its threshold (`make eval f=<feature>`); no secrets or unnecessary personal data in prompts or logs (AGENTS.md §3c).
6. **Contract check:** for every endpoint, event, table or AI output schema touched, compare names, fields, status codes and error codes against MAIN_PLAN §9/§10/§12a. List mismatches.
7. **Domain rule check:** every rule in AGENTS.md §3 holds in the diff. List violations with file:line.
8. **Safety check:** no secrets, tokens, `.env`, model weights, or hard-coded answers for known sample cases in product code.
9. **Idempotency check** (if the diff touches writes that can be retried): is the operation safe to repeat?
10. **Simplicity, conventions, readability and comment check:** simplest correct solution; language conventions (AGENTS.md §3b); meaningful names; functions about 30 lines at most; at most 2 levels of nesting; no magic numbers; one short comment above every new function, class and small block (AGENTS.md hard rules 5 to 7).
11. **Commit check (AGENTS.md §7):** `git log --format='%h %an%n%B' origin/main..HEAD`. Each commit has a Conventional Commit subject and a short why. **No `Signed-off-by`, no `Co-Authored-By`, no AI attribution.** The `Task <id>, by <Name>` line is optional: never flag it as missing. Suggest the exact reword if not.
12. **Status check:** `docs/status/track-<x>.md` lists this task, and every decision from this branch is in its Decisions section.
13. **Fresh with main:** `git log --oneline HEAD..origin/main` is empty, or tell me to rebase first.
14. Draft the PR title and a filled `.github/pull_request_template.md` body, linking the issue (`Closes #n`), and name the reviewer from the rotation (AGENTS.md §5).
Then show me the exact commands, `git push -u origin <branch>` and `gh pr create --title "..." --body-file <tmpfile> --reviewer <reviewer>`, followed by the rest of the PR cycle (AGENTS.md §4a). **Do not run them.** I run them, or I tell you to (AGENTS.md hard rule 1).
~~~~~

### `.claude/commands/review-pr.md` (fixed)
~~~~~
---
description: Review a teammate's PR against the master plan
argument-hint: <PR number>
---
Review pull request **#$ARGUMENTS** as a strict, independent reviewer from another track.

1. Gather context:
   ```bash
   gh pr view $ARGUMENTS --json number,title,author,body,files,commits,headRefName
   gh pr diff $ARGUMENTS
   gh pr checks $ARGUMENTS
   ```
   Read the related sections of `docs/MAIN_PLAN.md`, `docs/ARCHITECTURE.md` and the author's `docs/plan/TRACK_<X>.md`.
2. Check, in this order, and cite `file:line` for every finding:
   - **Ownership** (every path belongs to the author's track; frozen shared files changed only in a `contract-change` PR)
   - **Contract compliance** (§9 paths, fields, codes; §9.4 events; §10 tables; §12a AI output schemas)
   - **Domain rules and guarantees** (AGENTS.md §3, MAIN_PLAN §12)
   - **AI features** (AGENTS.md §3c: versioned prompt files, schema validation, tested fallback, fake LLM in tests, eval passed, no secrets or unnecessary personal data in prompts and logs, LLM output never decides money, permissions or stock)
   - **Scope** (only lines the task needs; boundaries kept)
   - **Failure handling** (timeouts, compensation, plain-language errors)
   - **Tests** (written first, cover the scenario and edge cases, none weakened) and **CI status**
   - **Readability** (could the author explain it to a judge in 30 seconds?) and **comments**
   - **Commits** (AGENTS.md §7: Conventional subject and why; no `Signed-off-by`, no `Co-Authored-By`, no AI attribution; the Task line is optional, never flag it)
   - **Decisions** (new choices are logged in the author's status file)
   - **Impact on my track** (does it change anything I consume?)
3. Classify findings as **Blocking**, **Should fix** or **Nit**. Be concise and concrete; suggest the fix.
4. Show me the review text first. After I confirm, post it with `gh pr review $ARGUMENTS --comment --body-file <tmpfile>`. Use `--approve` only when I explicitly say "approve".
5. Finally, give me a 5-line **"what this PR does and why"** summary, so I can explain my teammate's work in the viva.
~~~~~

### `.claude/commands/explain.md` (fixed)
~~~~~
---
description: Explain a file or module for viva prep (any part of the system)
argument-hint: <path to file or folder>
---
Explain **$ARGUMENTS** so that I can defend it to judges or interviewers who will question me about any part of the system.

Give me:
1. **One-sentence purpose**, the owner track, and which requirement (capability or scenario id in `docs/MAIN_PLAN.md`) it satisfies.
2. **How it works**: the main steps in plain words; point to the key lines (`file:line`).
3. **Why this design**: the alternatives we didn't pick and why (reference MAIN_PLAN §6, §12, §12a, §22 where relevant). For AI parts: the prompt, the model, the fallback and how it is evaluated.
4. **Edge cases** it handles, and what happens when a dependency is down.
5. **Numbers**: every constant or threshold in it, and where it comes from (business_rules, data pack, our choice).
6. **3 likely judge questions with crisp 2-sentence answers.**
7. **One live change** a judge might ask for here, and exactly which lines to edit.
Keep it under 50 lines. Don't modify any files.
~~~~~

### `.github/pull_request_template.md` (fixed)
~~~~~
## What
<!-- One or two lines. Closes #<issue> (task id, e.g. B4) -->

## Why
<!-- Capability or scenario id from the brief -->

## How tested
<!-- Test names, eval result, scenario script or curl. Paste short output if useful. -->

## Checklist
- [ ] Only my track's paths changed (or this is a `contract-change` PR)
- [ ] Rebased on latest `main`; tests written first and passing; `/pre-push` passed
- [ ] AI feature? Prompt file versioned, output validated, fallback tested, eval passed, fake LLM in tests
- [ ] Code is simple and easy to understand; short comment above each new function and block
- [ ] Commits follow AGENTS.md §7; no sign-off line, no AI co-author
- [ ] Decisions logged in `docs/status/track-<x>.md`
- [ ] Reviewer from the rotation requested
~~~~~

### `.github/ISSUE_TEMPLATE/task.md` (fixed)
~~~~~
---
name: Task
about: One task from a track plan (one issue = one branch = one PR)
title: "[<task id>] <short task name>"
labels: ["track-?"]
---

**Track and task id:** <!-- e.g. Track B, task B4 (docs/plan/TRACK_B.md §7) -->

**What to build:**
<!-- One or two lines. -->

**Capability or scenario:** <!-- id from the brief -->

**Depends on (other tracks):** <!-- interface and the stub to use meanwhile, or "none" -->

**Done when:**
- [ ] Tests written first and passing (and the eval, for AI features)
- [ ] Status file updated, decisions logged
~~~~~

### `.github/ISSUE_TEMPLATE/bug.md` (fixed)
~~~~~
---
name: Bug
about: Something does not work as the plan says
title: "fix(<scope>): <what is wrong>"
labels: ["bug"]
---

**What happened:**

**What should happen:** <!-- link the MAIN_PLAN section or scenario -->

**How to reproduce:** <!-- curl command, UI steps, test name, or prompt input for AI bugs -->

**Owner track:** <!-- A, B or C (see CODEOWNERS) -->
~~~~~

### `.github/ISSUE_TEMPLATE/config.yml` (fixed)
~~~~~
blank_issues_enabled: false
~~~~~

### `docs/status/track-a.md` (fixed)
~~~~~
# Track A status and decisions
<!-- Only Track A and Track A's agent sessions edit this file. Update it at every checkpoint and at the end of every task. -->

**Owner:** <Name> · **Last updated:** HH:MM

## Done (merged)
- 

## In progress
- 

## Next
- 

## Blockers / needs from other tracks
- 

## Contract notes (what other tracks must know)
- 

## Decisions (append only, newest last; every decision by the person or the agent)
<!-- Copy this block for each decision. -->
### D-A-001 · HH:MM · task A<n> · by <Name>
- **Decision:** <what we chose>
- **Why:** <one line>
- **Alternatives:** <what we did not pick>
- **Files:** <paths>
- **Affects other tracks:** no / yes (then a contract-change PR, MAIN_PLAN §20.5)
~~~~~

### `docs/status/track-b.md` (fixed)
~~~~~
# Track B status and decisions
<!-- Only Track B and Track B's agent sessions edit this file. Update it at every checkpoint and at the end of every task. -->

**Owner:** <Name> · **Last updated:** HH:MM

## Done (merged)
- 

## In progress
- 

## Next
- 

## Blockers / needs from other tracks
- 

## Contract notes (what other tracks must know)
- 

## Decisions (append only, newest last; every decision by the person or the agent)
<!-- Copy this block for each decision. -->
### D-B-001 · HH:MM · task B<n> · by <Name>
- **Decision:** <what we chose>
- **Why:** <one line>
- **Alternatives:** <what we did not pick>
- **Files:** <paths>
- **Affects other tracks:** no / yes (then a contract-change PR, MAIN_PLAN §20.5)
~~~~~

### `docs/status/track-c.md` (fixed)
~~~~~
# Track C status and decisions
<!-- Only Track C and Track C's agent sessions edit this file. Update it at every checkpoint and at the end of every task. -->

**Owner:** <Name> · **Last updated:** HH:MM

## Done (merged)
- 

## In progress
- 

## Next
- 

## Blockers / needs from other tracks
- 

## Contract notes (what other tracks must know)
- 

## Decisions (append only, newest last; every decision by the person or the agent)
<!-- Copy this block for each decision. -->
### D-C-001 · HH:MM · task C<n> · by <Name>
- **Decision:** <what we chose>
- **Why:** <one line>
- **Alternatives:** <what we did not pick>
- **Files:** <paths>
- **Affects other tracks:** no / yes (then a contract-change PR, MAIN_PLAN §20.5)
~~~~~

### `docs/AI_USAGE.md` (fixed, only if the brief asks for disclosure of AI used while building)
~~~~~
# AI usage while building (coding agents)
<!-- This file is about the coding agents we used, not the AI features inside the product (those are in MAIN_PLAN §12a). -->
<!-- Written by the human, not the agent. One section per task or area. -->

## <task id or area>
- **Tool and model:** <e.g. Claude Code, model and effort>
- **What the AI wrote:** <files or parts>
- **How I checked it:** <tests, review, manual run>
- **What I changed by hand:** <short list>
~~~~~

## 8. Templates (fill every [..] from the deck first, then the brief)

### `.github/CODEOWNERS` (template)
~~~~~
# Every path has exactly one owner track. Fill paths from MAIN_PLAN §7 and §18.1.
# Replace TRACK_A_USER, TRACK_B_USER and TRACK_C_USER with real GitHub usernames.

# Track A: [name]
/services/[svc]/        @TRACK_A_USER
/frontend/[app]/src/features/[feature]/   @TRACK_A_USER
/libs/[shared]/llm/     @TRACK_A_USER

# Track B: [name]
/services/[svc]/        @TRACK_B_USER

# Track C: [name]
/services/[svc]/        @TRACK_C_USER

# Frozen shared files (owned by one track, changed only by contract-change PRs)
/docker-compose.yml     @TRACK_A_USER
/Makefile               @TRACK_A_USER
/.github/workflows/     @TRACK_B_USER

# Shared docs and agent rules: every change needs all three
/AGENTS.md              @TRACK_A_USER @TRACK_B_USER @TRACK_C_USER
/CLAUDE.md              @TRACK_A_USER @TRACK_B_USER @TRACK_C_USER
/.claude/               @TRACK_A_USER @TRACK_B_USER @TRACK_C_USER
/docs/MAIN_PLAN.md      @TRACK_A_USER @TRACK_B_USER @TRACK_C_USER
/docs/ARCHITECTURE.md   @TRACK_A_USER @TRACK_B_USER @TRACK_C_USER
/prompts/               @TRACK_A_USER @TRACK_B_USER @TRACK_C_USER
~~~~~
- Replace the `/prompts/` line with one line per prompt folder, owned by the track that owns that AI feature, if prompts live per service.

### `AGENTS.md` (template)
~~~~~
# AGENTS.md: the single source of truth for every coding agent in this repo

> Claude Code reads `CLAUDE.md`, which only imports this file. Other agents (Antigravity, Codex, Cursor...) read this file directly. Change rules here, nowhere else, and only through a PR approved by all three tracks.

**Team:** three people, three mutually exclusive tracks. Track A: [Name, area]. Track B: [Name, area]. Track C: [Name, area].
**At the start of every session, ask "Which track is this session: A, B or C?" unless the user already said it.** All ownership rules below use that answer.

Your job is to produce **correct, small, easy-to-understand** code for your user's track, one task at a time, and to keep the plan, the status file and the code in sync.

## 0. Hard rules (always; these win over everything below)
1. **Never commit, push or touch GitHub unless the user says so in that message.** Do not run `git commit`, `git push`, `gh pr create`, `gh pr merge`, `gh pr review` or `gh issue create` on your own. Prepare the command or message, show it, and stop. (`.claude/settings.json` makes these commands ask for approval.)
2. **No AI co-author.** Never add `Co-Authored-By: Claude ...`, "Generated with ...", an AI vendor email, or any AI attribution to commits, PR text, issues or review comments. The human who commits is the only author.
3. **Commit messages follow Conventional Commits** (§7): a typed subject and a short why. No `Signed-off-by` line. There is no CHANGELOG.md and no SECURITY.md: the history is the change log.
4. **Stay inside your track.** Edit only the paths your track owns (§2, `.github/CODEOWNERS`). Never edit another track's files, even to fix an obvious bug: tell the user and draft the issue text instead.
5. **Every decision is logged** in your track's `docs/status/track-<x>.md` under "Decisions" (ID `D-<track>-NNN`), including decisions the agent makes. A decision that affects another track or a contract (MAIN_PLAN §9, §10, §12a) becomes a contract-change PR (§2).
6. **Small comments everywhere.** One short comment line above every function, class and small logical block (5 to 10 lines) saying what it does and why. Comments, type hints and other conventions apply only to the lines you write or change; never add them to untouched code.
7. **Touch only the files and lines the current task needs.** No reformatting, renaming, quote-style changes or "while I'm here" fixes. If you notice unrelated dead code or a bug, mention it; do not delete or fix it in this task. **Tests first** (§3a). [The single most important domain rule, e.g. "Money in integer paise".]
8. **Simple, conventional, readable code. Simplicity has priority whenever the simple version works correctly.**
   - **Simple first:** the simplest solution that is correct and meets the requirement. A plain, correct loop beats an elegant one-liner.
   - **Do not:** build a class hierarchy or design pattern where one function does the job; add config options, flags or parameters nobody asked for; add caching, extra validation, retries or notifications the task did not request; write a helper or abstraction used only once; add an LLM call where plain code does the job. Add complexity only when a real need appears, and log it as a decision.
   - **Follow the language's standard conventions** (§3b). **Meaningful names** (`payable_amount`, `reserved_qty`, `is_serviceable`); no single letters except loop counters.
   - Someone who did not write it, or a judge, should follow any function in about 30 seconds: functions of about 30 lines at most, files under about 300 lines, at most 2 levels of nesting, early returns, no magic numbers (name each constant and say where it comes from).
9. **The design comes from the system design deck** (`docs/input/`), summarised in `docs/ARCHITECTURE.md`. MAIN_PLAN §4 lists every place where the deck and the brief differ and what we do.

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
| A | [Name] | [paths] |
| B | [Name] | [paths] |
| C | [Name] | [paths] |
- Each path belongs to exactly one track. If a task seems to need another track's file, stop: the plan is wrong or a contract is missing. Tell the user.
- **Frozen shared files** (changed only through a `contract-change` PR by their owner track, approved by both others): [run file, Makefile, CI workflow, route files, shared library interfaces, LLM client interface, AGENTS.md, CLAUDE.md, .claude/, docs/MAIN_PLAN.md, docs/ARCHITECTURE.md].
- **Contract-change PR:** label `contract-change`, update MAIN_PLAN §9/§10/§12a (and ARCHITECTURE.md if the design changes) in the same PR, request both other tracks, add fields before renaming them, and log the decision.
- Until another track's interface is merged, use the stub or fake named in MAIN_PLAN §18.3. Never wait idle.

## 3. Non-negotiable engineering rules
[Fill 8 to 12 rules from the deck's guarantees and the brief's hard rules. Always include rules of these kinds where they apply:]
1. [Disqualification or restriction rules from the brief, including any limits on AI use.]
2. Never hard-code answers for the brief's sample cases. Tests may assert expected values; product code must compute them.
3. Contracts in MAIN_PLAN §9, §10 and §12a are fixed: match paths, fields, codes, event fields and AI output schemas exactly.
4. [Data ownership rule from the deck, e.g. "Each service owns its DB; never read another service's tables".]
5. [Correctness mechanisms from the deck, e.g. outbox, idempotency keys, atomic updates, signed webhooks.]
6. [Money, time and ID rules, e.g. integer minor units, UTC.]
7. Business logic goes in pure functions (no DB, no network) with unit tests; handlers stay thin.
8. Every external call (including every LLM call) has a timeout; retries only on idempotent calls.
9. Errors use one shared envelope with plain-language messages.
10. Secrets never in Git; new variables go to `.env.example` with safe dev values.
11. Avoid new libraries unless MAIN_PLAN §6 lists them.

## 3a. Test loop (how every change is built)
1. Write the failing test first. Show it to the user before writing the code.
2. Write the smallest code that makes it pass. Run only the changed module's tests: [e.g. `pytest -q -x --tb=short services/<svc>/tests`].
3. Red? Read the short error, fix it, rerun. **At most 3 tries on the same failure**, then stop and report what you tried.
4. Never weaken, skip or delete a test to make it pass. If a test must change, say why and log it as a decision.
5. Test names say the behaviour, e.g. `test_reserve_rejects_when_stock_short`.
6. Tests for concurrency, retries or duplicates must pass 5 runs in a row before a PR, because a race can pass once by luck.
7. AI features: unit tests use the **fake LLM client** with recorded responses (never a real API call); quality is checked by the feature's eval set (§3c).

## 3b. Coding conventions (per language; fill for the stack in the deck)
- **Python:** PEP 8 and PEP 257 docstrings for public functions; type hints on every signature; `snake_case` functions and variables, `PascalCase` classes, `UPPER_CASE` constants; imports grouped (standard library, third party, local); f-strings; no wildcard imports; `ruff` for lint and format, line length 100.
- **TypeScript / React:** ESLint + Prettier; `camelCase` variables and functions, `PascalCase` components and types, `useThing` hooks; function components; no `any` unless explained in a comment.
- **SQL:** lowercase `snake_case`, plural table names, explicit column lists (no `SELECT *` in product code).
- **Prompts:** Markdown files, one per prompt and version (`<feature>.v<n>.md`), with a header listing the input variables and the expected output schema.
- [Add or remove languages to match the deck's stack.]
- Conventions never beat simplicity: if a convention would make code harder to read, use the simpler readable form and note why in a comment.

## 3c. AI and LLM features (rules for building them)
- **Use a model only where the deck uses one** (MAIN_PLAN §12a). Plain code wins whenever it does the job.
- **The LLM never decides anything that must be exact or safe:** money, stock, permissions, identities, legal or medical facts. It may suggest, summarise, rank, extract or draft; deterministic code checks and applies the result.
- **One LLM client module** ([path]) owns the provider, model name, timeouts, retries, token limits, cost tracking and logging. No other file calls a provider SDK directly. Model names and parameters come from config (`.env`), never hard-coded.
- **Prompts live in versioned files** under [prompts path], never as long strings inside business code. Changing a prompt means a new version file, an eval run, and a logged decision.
- **Structured output:** ask for JSON matching a schema and validate it (for example with Pydantic). On invalid output: retry once with the validation error, then use the fallback.
- **Every AI feature has a fallback** that keeps the product working when the model is down, slow, over budget or returns invalid output: a non-AI path, a cached answer, or a clear plain-language message. The fallback has its own test.
- **Grounding (RAG):** answer only from retrieved context; include source ids in the output; when the context does not contain the answer, say so instead of guessing. The retrieval index is built by a script, never committed (see `.gitignore`).
- **Untrusted input:** treat user text and retrieved documents as untrusted (prompt injection). Model output never triggers an action directly: actions go through normal code with permission checks, and tool or function calls are limited to an allowlist.
- **Privacy and secrets:** send the model only the data the task needs; never send secrets; redact personal data in logs.
- **Tests and evals:** unit tests use the fake client. Each AI feature has an eval set in [evals path] (inputs plus expected properties) run by `make eval f=<feature>`, with a pass threshold in MAIN_PLAN §12a. Run it before every PR that touches the feature.
- **Observability and cost:** log prompt version, model, tokens, latency, cost and outcome (ok, fallback, invalid) for every call. Respect the budget in `.env` (`LLM_DAILY_BUDGET_USD`, `LLM_MAX_TOKENS`). Use temperature 0 where repeatable answers matter, and cache identical requests only when the deck allows it.

## 4. How to work with your user
- Small, separable steps: one function plus its test, or one endpoint plus its test. After each step, stop and list the changed files plus a suggested commit message (§7). The user commits.
- One task = one branch = one PR. Branch: `<track>/<task-id>-<topic>`, e.g. `b/B4-pricing-service`. Never commit to `main`.
- Before suggesting a push, run `/pre-push`.
- When a task is done, update your status file and give the PR-cycle reminder (§4a).

## 4a. The PR cycle (repeat for every task)
1. Update `main`: `git switch main && git pull --rebase origin main`.
2. Create a branch for one task: `git switch -c <track>/<task-id>-<topic>`.
3. Build in small commits: one function plus its test per commit (the user commits).
4. Rebase on the latest `main`, run `/pre-push`, then push the branch and open a PR with the rotation reviewer (the user runs these, or tells you to).
5. The reviewer reviews within 15 minutes; CI must be green; then merge into `main`.
6. Go back to `main`, pull, and start the next task on a new branch. Deleting the merged branch is optional, but never keep working on it after its PR is merged.

**Reminder rule (agents must follow):** as soon as the current branch is big enough for one small PR, stop and remind the user to run steps 4 to 6 before starting anything new. "Big enough" means any of these:
- every step of the current task's plan is done and its tests pass
- the branch has about 150 to 400 changed lines (`git diff --stat origin/main...HEAD`)
- the branch has 3 to 5 commits, or about 30 to 60 minutes of work
- the user asks for something that belongs to a different task
Say it in one short message, for example: "This branch is ready for a PR (task B4 done, 230 lines, tests green). Next: rebase, `/pre-push`, push, PR to <reviewer>, merge, then start the next task from an updated main."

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
[make targets or scripts from MAIN_PLAN §7 and §16: up, down, seed, test, lint, eval, scenarios, load test, smoke]
```
[Ports or URLs of each service.]

## 7. Commit messages (Conventional Commits)
```
<type>(<scope>): <what changed, imperative, max 72 characters>

<why, in 1 to 3 short lines>
Major change: <one line; only when behaviour others will notice changes>

Closes #<issue>
```
- type: feat, fix, test, docs, refactor, perf, chore, ci, build. scope: the service, library, app or prompt.
- Lowercase imperative subject, no full stop. One logical change per commit.
- Required: the subject and a short why. Optional: `Major change:` (only when behaviour changes) and `Closes #<issue>`.
- The `Task <id>, by <Name>` line is **optional**. Do not require it, do not ask for it, do not flag it as missing in `/pre-push` or reviews, and leave it out of the commit messages you suggest.
- Never add `Signed-off-by`, `Co-Authored-By` or any AI attribution.
- Release notes: `git log --grep "Major change" --format="%h %an %s%n%b"`.

## 8. Slash commands available
`/sync` · `/start-task <task id or issue>` · `/pre-push` · `/review-pr <number>` · `/explain <path>`
~~~~~

### `docs/ARCHITECTURE.md` (template; everything from the deck)
~~~~~
# [Project] architecture

> Short, stable view for people and agents. Source: the system design deck in `docs/input/`. Details and exact contracts: `docs/MAIN_PLAN.md` (§9 contracts, §10 tables, §11 flows, §12 guarantees, §12a AI features). Changes only through a `contract-change` PR approved by all three tracks.

## 1. What the system does
- [3 to 5 bullets: users, main capabilities, the guarantees the deck promises, what the AI features do]

## 2. Big picture
```
[ASCII diagram from the deck's overview: clients, edge, services, data stores, broker, LLM client and provider, retrieval index, external systems, monitoring]
```

## 3. Components
| Component | Track | Data store | Job | Calls (sync) | If it is down |
|---|---|---|---|---|---|
| [name] | [A] | [db or none] | [one line] | [names] | [user impact and why it is safe] |

## 4. AI and LLM components
| Feature | Track | Model / provider | Input | Output (schema) | Grounding data | Fallback |
|---|---|---|---|---|---|---|
| [feature] | [B] | [model] | [what goes in] | [schema name] | [index or none] | [non-AI path] |
- [Where the LLM client sits, how prompts are versioned, how evals run, cost and latency budget.]

## 5. Access and security
- [Roles and route groups, tokens, internal calls, webhook checks, secrets, admin access, prompt-injection defences]

## 6. Data ownership
- [Ownership rule, ID rule, money and time rules]
| Data store | Owner track | Main tables |
|---|---|---|

## 7. Events
| Topic | Key | Producer | Main consumers |
|---|---|---|---|
- [Delivery rules: outbox, at-least-once, idempotent consumers, dead letters]

## 8. Key flows
- [The main transaction step by step, where AI steps happen, what runs after it, failure paths]

## 9. Guarantees
| Guarantee | Mechanism |
|---|---|

## 10. Deployment
- [Local or demo setup; production answer from the deck: replicas, standby, read replicas, backups, broker size, model hosting, sharding decision]

## 11. Where decisions and changes are recorded
- Decisions: `docs/status/track-<x>.md`. Contract changes: MAIN_PLAN §9/§10/§12a and this file, same PR. History: commit messages (no CHANGELOG).
~~~~~

### `docs/MAIN_PLAN.md` (template; keep these section numbers, other files refer to them)
~~~~~
# [Project]: Master Plan

> **Team:** three people, three mutually exclusive tracks (A, B, C; see §18). Every part of this plan names its owner track.
> Single source of truth. Track files add detail but never contradict this file. Changes only through a `contract-change` PR approved by all three tracks.

## 0. How to use these documents
[Table: order, file, who reads it, purpose. Rows: ARCHITECTURE.md, this file, TRACK_A/B/C.md, status/track-a/b/c.md, AGENTS.md (rules for every agent; CLAUDE.md only imports it), docs/input/, slash commands.]

## 1. The brief, in facts
[Table of facts: event, time box, team size, required stack, forbidden tech, deliverables. Then 1.1 scoring with weights, 1.2 capability levels or milestones, 1.3 what to do in the first 20 minutes if the real brief differs.]

## 2. North star
[3 to 5 bullets: what "winning" means for this brief, including what the AI features must visibly do.]

## 3. Strategy rules
[8 to 10 rules, e.g. correctness beats polish, contract first, pure domain logic, data-driven rules, never hard-code sample answers, scenario runner as proof, working end-to-end early, everyone can explain everything, simplest design that meets the requirements, small reviewed commits.]

## 4. Deck vs brief: differences and decisions
| # | Deck says | Brief says | What we do | Status |
|---|---|---|---|---|
| 1 | [..] | [..] | [deck choice kept / added to meet M-id / our default] | [OK / NEEDS DECISION] |

## 5. Architecture overview
[ASCII diagram. 5.1 component table: name, port, track, data store, job, sync calls, if down. 5.2 infrastructure table. 5.3 boundaries considered for merging, with the decision and reason, from the deck where it says.]

## 6. Tech stack, with the reason for each choice
[Table: layer, choice, one-line reason. Use the deck's stack. Then "Not used, on purpose" with reasons.]

## 7. Repository structure
[Full folder tree with one comment per folder, and the internal layout of one service. Mark the few shared hot files.]

## 8. Conventions
[8.1 money and numbers, 8.1a simple and readable code (same rules as AGENTS.md hard rule 7: simplest correct solution first, language conventions, meaningful names), 8.1b language conventions (same as AGENTS.md §3b), 8.2 IDs and time, 8.3 API style, 8.4 shared error codes, 8.5 config and secrets, 8.6 logging and metrics.]

## 9. Contracts
[9.1 public API table: method, path, access, owner, purpose. 9.2 exact request and response JSON for the key endpoints. 9.3 internal APIs. 9.4 events: envelope, topic table (key, events with fields, producer, consumers), delivery rules. 9.5 shared library function signatures.]

## 10. Data model
[One block per data store: every table with columns, types, keys, constraints and indexes. Money and time types stated.]

## 11. Key flows
[11.1 main flow, numbered steps, sync part and async part. 11.2 failure and edge paths table: situation, what happens, track. 11.3 any timed or late data event in the brief.]

## 12. Correctness mechanisms
[One subsection per guarantee from the deck, with the exact algorithm or SQL and a worked example using the brief's numbers.]

## 12a. AI and LLM features
[12a.1 feature table: feature, owner track, where in the flow, model and provider (from the deck), prompt file and version, input, output JSON schema, grounding data (index, source, refresh), fallback, latency budget, cost budget.
12a.2 LLM client interface: function signatures, config variables, timeout, retry, token limit, logging fields; the fake client and how recorded responses are stored.
12a.3 prompts: location, naming (`<feature>.v<n>.md`), header format (inputs, output schema), how a new version is introduced.
12a.4 retrieval (if any): what is indexed, chunking, embedding model, top-k, how the index is built by script, how sources are cited.
12a.5 evals: one eval set per feature (inputs and expected properties), metric and pass threshold, command `make eval f=<feature>`, when it runs.
12a.6 safety: what the model must never decide, prompt-injection defences, tool allowlist, personal data rules, plain-language messages when the AI is unavailable.]

## 13. Resilience matrix
[Table: component down, user impact, why it is safe. Include the LLM provider: slow, down, over budget, invalid output.]

## 14. Security
## 15. Observability
## 16. Testing strategy
[Table: level, what, track, command. Levels: unit on pure logic (every worked example from the brief), property tests, concurrency, idempotency, AI unit tests with the fake client, AI evals per feature, scenario runner (one script per brief scenario, each owned by one track), load test, smoke end-to-end, CI.]

## 17. Data handling
[Validation script, every data trap in the brief and how we handle it, which rules live in data or config.]

## 18. Work division
[18.0 before the split: Phase 0 is built by the lead (Track A by default) with the others reviewing, and merged first: hygiene files, layout, every service starting with a health check, stubbed routes and pages, dependencies, run file, Makefile, CI, LLM client interface and fake client, shared library stubs.
18.1 track table: owner, services, data stores, shared library parts, infra, data loaders, UI pages, AI features, tests, capabilities, points. Every path, task, scenario and AI feature in exactly one row (mutually exclusive).
18.2 scenario ownership: each brief scenario owned by one track.
18.3 interfaces between tracks: provider track, consumer track, contract (§9/§10/§12a), merge-by time, stub or fake to use until then.
18.4 what each member must explain about the other two tracks.]

## 19. Timeline
[Clock table by phase and track: Phase 0 together, then the three tracks in parallel, with hourly checkpoints, the GOLD milestone (main journey works end to end, AI features on the fake or real model), any timed data drop, feature freeze and rehearsal. Hourly checkpoint ritual: everyone rebases, updates their status file, 2-minute stand-up.]

## 20. Team sync protocol
[20.1 setup: one shared repo; each person works on their own branch per task and opens PRs into main; branch protection (PR required, 1 approval, CI green, no force push, branch up to date); labels (track-a, track-b, track-c, contract-change, bug, scenario, ai); board.
20.1a staying in sync: fetch and rebase on origin/main at every session start, after every teammate merge and before every push (AGENTS.md §4a).
20.2 branches and commits: no agent commits or pushes unless told; no AI co-author lines; one task = one branch = one PR named `<track>/<task-id>-<topic>`; Conventional Commits with a short why, no sign-off and no Task line required (AGENTS.md §7); commit every 20 to 40 minutes; PRs under about 400 lines; PR cycle and reminders (AGENTS.md §4a); `/pre-push` before every push.
20.3 ownership boundaries and frozen shared files (AGENTS.md §2).
20.4 review rotation: A reviews B, B reviews C, C reviews A, within 15 minutes.
20.5 contract changes: `contract-change` label, MAIN_PLAN and ARCHITECTURE updated in the same PR, both other tracks approve, add fields before renaming, decision logged.
20.6 how each session sees teammates' work: `/sync`, the three status files, `git log HEAD..origin/main`.]

---

## 21. Demo script
[Minute by minute, with the exact commands, clicks and the scenario runner.]

## 22. Viva preparation
[20 to 40 likely questions with crisp 2 to 3 line answers, covering every design choice and number in the deck.]

## 23. Live-change playbook
[Likely change requests, and the exact file or table row to edit for each.]

## 24. Plan B
[Cut list in order, and what is never cut.]

## 25. Deliverables checklist
[Every deliverable the brief requires, with its owner track, plus: ARCHITECTURE.md matches the code, every AI feature passes its eval, every decision logged, tag v1.0.0.]

## 26. Glossary
[Every domain and technical term, in one line each.]
~~~~~

### `docs/plan/TRACK_<X>.md` (template; one file each for A, B and C)
~~~~~
# Track [X]: [name]

> **Owner:** [Name] · **Reviews:** Track [next] · **Reviewed by:** Track [previous]. Only this track edits the paths in §2.
> Derived from `docs/MAIN_PLAN.md`. If anything here conflicts with MAIN_PLAN, MAIN_PLAN wins.

## 1. Mission
[2 to 3 lines: what this track delivers and which guarantees, AI features and points it carries.]

## 2. You own
[Services, library modules, infra, data loaders, UI pages, prompts, eval sets, scripts and scenarios: exact paths. Must match CODEOWNERS; no path shared with another track.]

## 3. Interfaces you provide
[Endpoints and events, with links to MAIN_PLAN §9.]

## 4. Interfaces you consume
[What you call or listen to from the other two tracks, the merge-by time (MAIN_PLAN §18.3), and the stub or fake to use until it exists.]

## 5. Detailed design
[One subsection per component: tables, endpoints, the pure functions with their rules, workers, edge cases, the exact algorithm, worked examples from the brief. For each AI feature: prompt file, input, output schema, grounding, fallback, eval set and threshold (MAIN_PLAN §12a).]

## 6. Frontend
[Pages, components, states (loading, error, empty), and the API calls each makes.]

## 7. Task list, in build order (one GitHub issue per line)
| # | Task | Commit subject(s) |
|---|---|---|
| [X1] | [task, 30 to 90 min] | `[type(scope): subject]` |

## 8. Tests you must have
[Exact test cases with inputs and expected outputs, taken from the brief's examples. AI features: fake-client unit tests, fallback tests, and the eval set with its threshold.]

## 9. Definition of done
- [ ] [checkable items]

## 10. You must be able to explain
[The parts of the other two tracks this track depends on, for the viva.]
~~~~~

## 9. Final steps
1. Create every file, plus empty folders (with `.gitkeep`) for the layout in MAIN_PLAN §7.
2. Run `git init -b main` if needed. Do not commit, push or create anything on GitHub.
3. Check your work:
   - `.claude/settings.json` is valid JSON, and `CLAUDE.md` starts with `@AGENTS.md`.
   - No file except AGENTS.md defines agent rules; references say "AGENTS.md §n".
   - **Mutually exclusive tracks:** every path in MAIN_PLAN §7 appears in exactly one track in CODEOWNERS and AGENTS.md §2; every task, scenario and AI feature belongs to exactly one track; every cross-track need is in MAIN_PLAN §18.3 with a stub.
   - Every mandatory capability and scenario in the brief maps to at least one task.
   - Every component in the deck appears in ARCHITECTURE.md, MAIN_PLAN §5 and §10, and at least one task.
   - Every AI feature in the deck has a row in MAIN_PLAN §12a with prompt file, output schema, fallback and eval threshold, and an owner track.
   - Every row in MAIN_PLAN §4 has a status.
   - `.gitignore` covers the deck's stack and AI artefacts; `.env.example` has every LLM variable with the fake provider as default.
   - No file contains `Co-Authored-By` or `Signed-off-by` except the rules that forbid them.
4. Fill in the three names and GitHub usernames from the team line (or ask for them).
5. Report back in 12 lines or fewer:
   - the three tracks with owner, scope and the AI features each owns
   - the deck vs brief differences, with every **NEEDS DECISION** row first
   - the Phase 0 checklist for the lead, and each track's first task after Phase 0
6. Suggest the first commit, but do not run it:
   `git add . && git commit -m "chore: add project plan, agent rules and templates" -m "Set up AGENTS.md, track plans, slash commands and GitHub templates from the design deck."`
