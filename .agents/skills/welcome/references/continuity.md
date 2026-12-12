# Welcome continuity mode

Use this reference for `$welcome continue` or an explicit request to pick up prior work. It is a read-only briefing, not a task executor.

## Scope and evidence

1. Resolve the caller's current directory and nearest Git root. Use that root's own instructions, role files and outputs; do not substitute a parent workspace or inspect sibling repositories.
2. Start with the current conversation. Then check, when present, the target's `.agents/skills/welcome/outputs/context.md`, the latest relevant `report-*.md`, open `- [ ]` items in `.agents/roles/*/TASKS.md`, relevant plan files under `.agents/skills/*/outputs/`, and scoped `git status`/recent history.
3. Read only files connected to the active project and recent request. Treat dates and status claims as unverified until checked against current files or Git evidence.
4. Do not inspect stored agent transcripts or private `MEMORY.md` files unless the user explicitly asks to use that source. Never read secrets or copy transcripts/history into a handoff.
5. A missing context file is not an error. If project-local evidence is absent, use the current conversation and Git metadata; do not invent unfinished tasks.

## Report

Summarize the last confirmed work, open or blocked tasks with their source, relevant plans or prior recommendations whose status is unknown, and uncommitted changes. Distinguish current facts from stale or uncertain evidence. End with one practical next step.

If no continuity evidence exists, say so and switch to orientation mode with up to three evidence-based next steps. Do not create a file, update a task, close work, run tests, or perform Git writes.

## Self workspace

At the Self workspace root, read root `AGENTS.md` and relevant role task lists. Do not search all product repositories. If a product is named, use only its independent repository and its own instruction chain. Never read `01_Brain/secrets/`; read other private Brain areas only when the user's request needs them.


## Interpret records and verify baselines

Treat checked tasks as claims until their evidence is confirmed. An unchecked accepted task remains open unless current evidence shows completion. A plan without an approval record is not authorization to execute; an old recommendation is still only a suggestion. Previous passing checks may be stale, and a changed file does not establish who changed it or why.

When a relevant revision is recorded, compare only that target and bounded history using read-only Git commands (`rev-parse`, `status`, `log`, and `diff`). If no revision is recorded, state that there is no comparison baseline. Never fetch, checkout, reset, stash, or alter the index to reconstruct continuity. Prefer the current conversation, explicit handoffs, relevant task lists, and targeted project evidence; do not enumerate all memories, old outputs, global sessions, or unrelated repositories.
