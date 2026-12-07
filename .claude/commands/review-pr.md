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
