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
   - **Plan:** 2 to 5 logical pieces for the whole PR. Each piece = one commit (code + its tests), any size, with its commit message (AGENTS.md §7) and a **"Verify:"** line (the test, eval, command or manual check that proves it works).
   Wait for my approval.
6. Build the PR piece by piece, test first (AGENTS.md §3a): failing test, then code, then run the tests. After each piece, show the changed files and the suggested commit message and keep going unless I say stop. **Do not commit**; wait for me before step 2.
7. Log every decision you made in `docs/status/track-<x>.md` under Decisions.
8. When every part of the PR scope is done and its tests and eval gates pass, stop and remind me to run the PR cycle (AGENTS.md §4a). There is no PR size limit.
Rules: only my track's paths (AGENTS.md §2), the domain rules in AGENTS.md §3, the AI rules in AGENTS.md §3c, pure domain functions, simple and readable code, one short comment above every function and small block, exact contract names, no commits or pushes unless I say so.
