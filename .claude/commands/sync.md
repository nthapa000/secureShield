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
