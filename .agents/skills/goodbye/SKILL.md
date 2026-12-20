---
name: goodbye
description: >
  Session-closing tour, the mirror of welcome. Fixes stale or contradictory facts in
  MEMORY.toon, AGENT.md / AGENTS.md / CLAUDE.md and .agents/ or docs/ files, suggests 5
  native skills that would have helped this session, gives 5 concrete prompt/context
  tips, proposes 5 evidenced tasks for tomorrow, refreshes the welcome continuity
  cache, then commits by file name without asking and asks only before push. Use when
  the user says "/goodbye", "wrap up", "end of session", "close out", "let's finish for
  today". Not for a daily status table (use sup), planning new work (plan-loop) or
  starting a session (welcome). Takes 15-20 minutes, runs no tests, works in any repo.
---

# /goodbye

Close the session so the next one does not start cold. Works in any repo and stack; no
project toolchain needed. Target 15-20 minutes (siblings: `/sup` 5-10, `/plan-loop` 25-30).
A project's own full `goodbye` flow wins; `LOCAL.md` in this folder overrides this file.

## Budgets

| Step | Limit |
| --- | --- |
| Doc scan | about 15 files, targeted reads |
| Doc fixes | 5-8; the rest reported as left open |
| Skills / tips / tasks | 5 each (fewer if five real ones do not exist) |
| History | this session's context only |
| Tests | none; sub-agents rarely needed (cheapest capable model, at most 5) |

Drop an item whose evidence takes longer than about 30 seconds to find.

## Workflow

Doc fixes come before the commit so the commit includes them.

1. **Docs and memory.** Check `MEMORY.toon` files, agent rule files and `.agents/` / `docs/`
   for stale facts, contradictions and missing knowledge that is costly to rediscover. Fix only
   with evidence; when it is unclear which side is right, report `needs_review` and ask the
   user. Skip absent structures silently. Rules: `references/docs-sweep.toon`,
   `references/memory-hygiene.toon`. Append memory with `scripts/memory_append.py` in the shape
   of `templates/memory-entry.toon`; check links with `scripts/docs_link_check.py`.
2. **5 unused skills.** Candidates come only from the skill inventory your environment shows
   you; never keep a copied list here. Name the moment each would have helped and how to
   trigger it. Rules: `references/skill-suggestions.toon`; shape: `templates/skill-suggestions.toon`.
3. **5 prompt/context tips.** Observation, why it matters, rephrased suggestion; include what
   worked. Catalogue: `references/prompt-tips.toon`.
4. **5 tasks for tomorrow** (`scripts/tomorrow_tasks.py --json` drafts them;
   `templates/tomorrow-tasks.toon`) and the **continuity cache** for `/welcome`:
   `scripts/tomorrow_tasks.py --cache` overwrites `.agents/skills/welcome/outputs/context.toon`
   (shape: `templates/continuity-cache.toon`). Rules: `references/handoff.toon`.
5. **Commit.** `scripts/uncommitted_scan.py --json`, then commit this session's files by name
   in the project's message style, without asking. Ask one line before push, and before a
   first `-u` push. Procedure: `references/handoff.toon`.

## Output contract

Chat summary in this order: Doc improvements (`file:line - before -> after - reason`, plus
`needs_review`), 5 skills, 5 tips, 5 tasks, Git (hash, message, push status). Fields follow
`templates/session-report.toon`. No separate log file unless the user asks; then write
`outputs/session-report-YYYY-MM-DD.toon`.

## Boundaries

- Do not reinterpret decisions or requirement text, delete sections or mark an open decision
  closed; stop and ask instead.
- Secrets, tokens and `.env` values never go into any output; report file name and risk only.
- Git: never `git add -A` (another session's staged files would leak in), `--no-verify`,
  `--force`, `reset --hard` or `rebase -i`. Fix a failing hook instead of bypassing it. Confirm
  with `git log -1 --oneline`.
- Write only under `.agents/`, never to a local `.claude/`.

## Files

| Path | Use |
| --- | --- |
| `references/docs-sweep.toon` | Step 1 scan list, questions, allowed edits, rule capture |
| `references/memory-hygiene.toon` | Step 1 keep/drop table and memory checks |
| `references/skill-suggestions.toon` | Step 2 procedure and job-to-skill map |
| `references/prompt-tips.toon` | Step 3 habit catalogue |
| `references/handoff.toon` | Steps 4-5: tasks, cache, commit, push, summary |
| `templates/*.toon` | memory-entry, skill-suggestions, tomorrow-tasks, continuity-cache, session-report |
| `scripts/memory_append.py` | append a dated `MEMORY.toon` row; refuses secrets |
| `scripts/docs_link_check.py` | broken relative links in Markdown |
| `scripts/tomorrow_tasks.py` | draft tasks; `--summary`; `--cache` writes the welcome cache |
| `scripts/uncommitted_scan.py` | uncommitted files per repo, risky ones flagged |
| `scripts/_toon.py` | vendored kit TOON codec (lets a global install run); keep identical |
| `tests/test_*.py` | `python -m pytest tests -q`, one file per script |

All scripts take `--json` (output has `status`) and `--selftest`; read-only unless `--write` / `--cache`.
