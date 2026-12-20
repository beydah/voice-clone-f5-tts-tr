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

## Precedence

A project's own full `goodbye` flow wins. `LOCAL.md` in this folder overrides this file.

## Harnesses

| Harness | Detect by | Ask tool / models |
| --- | --- | --- |
| Claude Code | `Skill` tool, "available skills" list in the system reminder | `AskUserQuestion`; `haiku` / `sonnet` / `opus` |
| Codex | Codex tool list | its ask tool; `sol` / `terra` / `luna` |
| Antigravity / Gemini | its workflow list | its ask tool; `flash_lite` / `flash` / `pro` |

Cursor and MiniMax Code read `~/.claude/skills`, `~/.codex/skills` and `~/.agents/skills`;
OpenBot imports skills as zip files. Install a missing global copy with
`python .agents/tools/skill_sync.py` (never `outputs/` or `state/`). Sub-agents are rarely
needed; at most 5.

## Budgets

| Step | Limit |
| --- | --- |
| Doc scan | about 15 files, targeted reads |
| Doc fixes | 5-8; the rest reported as left open |
| Skills / tips / tasks | 5 each (fewer if five real ones do not exist) |
| History | this session's context only |
| Tests | none |

Drop an item whose evidence takes longer than ~30 seconds to find.

## Workflow

Doc fixes come before the commit so the commit includes them.

1. **Docs.** Check `MEMORY.toon` files, agent rule files and `.agents/` / `docs/` Markdown for
   stale facts, contradictions and missing costly-to-rediscover knowledge. Fix only with
   evidence; when it is unclear which side is right, report `needs_review` and ask. Skip absent
   structures silently. Read `references/rules-and-docs-sweep.md`, and
   `references/memory-hygiene.md` before touching `MEMORY.toon`
   (`scripts/memory_append.py`, `scripts/docs_link_check.py`).
2. **5 unused skills.** Take candidates only from the current harness's native inventory (in
   Claude Code, the session's "available skills" reminder); never keep a copied list here, it
   goes stale. Name the moment each would have helped and how to trigger it. Repo
   `.agents/skills/**` files count only as labelled "project patterns" when no native fit
   exists. Guide: `references/skill-suggestion-guide.md`.
3. **5 prompt/context tips.** Observation, why it matters, rephrased suggestion; include what
   worked. Catalogue: `references/prompt-engineering-tips.md`.
4. **5 tasks for tomorrow** and the **continuity cache** for `/welcome`
   (`scripts/tomorrow_tasks.py`; rules in `references/commit-and-handoff.md`).
5. **Commit.** `scripts/uncommitted_scan.py`, then commit this session's files by name with a
   message in the project's style, without asking. Ask one line before push; ask before a first
   `-u` push. Procedure: `references/commit-and-handoff.md`.

## Output contract

Chat summary in this order: Doc improvements (`file:line - before -> after - reason`, plus
`needs_review`), 5 skills, 5 tips, 5 tasks, Git (hash, message, push status). Template in
`references/commit-and-handoff.md` and `templates/session-report.toon`. No separate log file.

## Boundaries

- Do not reinterpret decisions or requirement text, delete sections or mark an open decision
  closed; stop and ask instead.
- Secrets, tokens and `.env` values never go into any output; report file name and risk only.
- Git: never `git add -A` (another session's staged files would leak in), `--no-verify`,
  `--force`, `reset --hard` or `rebase -i`. Fix a failing hook instead of bypassing it. Confirm
  with `git log -1 --oneline`.
- Write only under `.agents/`, never to a local `.claude/`.

## Files

| Templates | Use |
| --- | --- |
| `templates/memory-entry.toon` | dated, append-only memory entry |
| `templates/skill-suggestions.toon` | Step 2 items |
| `templates/tomorrow-tasks.toon` | Step 4 items |
| `templates/commit-message.toon` | Step 5 message |
| `templates/session-report.toon` | hand-off summary |

| Scripts (`--json`, `--selftest`, read-only unless `--write`) | Use |
| --- | --- |
| `scripts/memory_append.py` | append a dated `MEMORY.toon` entry; refuses secrets |
| `scripts/docs_link_check.py` | broken relative links in Markdown |
| `scripts/tomorrow_tasks.py` | draft tasks; `--summary` for the cache |
| `scripts/uncommitted_scan.py` | uncommitted files per repo, risky ones flagged |
| `scripts/_toon.py` | vendored kit TOON codec; keep identical, do not edit |
