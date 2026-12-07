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
