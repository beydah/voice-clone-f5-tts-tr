---
name: goodbye
description: Close out a work session with a concise, evidence-based handoff. Use for $goodbye, end-of-session summaries, or preparing a clear restart point.
---

# Goodbye — session closeout

Summarize the current work so the next session can resume without guessing. Follow the target repository's `AGENTS.md` and `README.md`; keep each independent repository's scope separate.

## Review

- Use the current conversation and explicitly relevant project evidence. Do not search old agent transcripts or private `MEMORY.md` files by default.
- Review the current Git status and the small set of files directly involved in this session. Do not run tests or broad audits as part of closeout.
- Identify documentation or role-contract facts that became outdated. Report proposed corrections with file and evidence; make edits only when the user asked for documentation changes or included them in the authorized work.
- Suggest up to five relevant unused skills, concrete prompt improvements grounded in this session, and next actions. Do not invent history, priorities, or backlog items.
- Keep secrets, health, finance, journal and client content out of the summary. Mention a sensitive file by category only when necessary.

## Git and external actions

Git inspection is read-only. Never initialize a repository, stage files, commit, push, publish, or contact anyone as part of closeout. If changes are uncommitted, summarize the named paths and leave them untouched. A separate explicit user request is required for Git or external actions.

## Output

Return a compact report in chat: completed work and evidence; open or blocked work; proposed documentation corrections; useful skills and prompt improvements; next actions; and Git status. Save a handoff file only when the user requests one, under the target repository's documented ignored output location.
