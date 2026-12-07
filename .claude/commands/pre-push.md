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
