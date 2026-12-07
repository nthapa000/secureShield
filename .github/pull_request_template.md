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
