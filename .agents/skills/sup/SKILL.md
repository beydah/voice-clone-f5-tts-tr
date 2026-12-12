---
name: sup
description: Prepare a short daily stand-up from the current repository's recent evidence. Use for $sup, daily status, or questions about yesterday's work and today's next steps.
---

# Sup — daily stand-up

Keep the review to 5–10 minutes. Follow the nearest `AGENTS.md` and `README.md`, and treat nested Git repositories as separate projects.

## Yesterday

- Check the previous local calendar day using the user's stated timezone when known. If it has no evidence, say so; do not silently substitute an older date.
- Use `git log` and a scoped `git status` as the primary repository evidence. Use the current conversation only for work that Git cannot show.
- Do not inspect stored agent transcripts, private role memory, production systems, or account data unless the user explicitly asks for that source.

## Today

- Suggest up to five concrete, unblocked tasks supported by open user-requested work, current code, or documented acceptance criteria.
- Verify open task items against current files or Git evidence when that can be done quickly. Mark uncertain or stale items as needing review; never fabricate work.
- Avoid deep audits, full test runs, broad refactors, and network requests in a stand-up.

## Output and boundaries

Return two compact tables, one for yesterday and one for today, with columns **When / What / Why / How / Value**. Use fewer than five rows if the evidence supports fewer. Add at most three short notes for missing evidence, blockers, or important scope boundaries.

This skill is read-only. Never initialize Git, edit files, stage, commit, push, publish, or write to a live service. Report uncommitted changes by category and path without changing them. Use the user's timezone for dates; if it is unknown, state the date basis.
