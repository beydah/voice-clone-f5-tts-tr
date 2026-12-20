---
name: sup
description: >
  Quick daily stand-up. Rebuilds what was done yesterday (git history plus the newest
  session log tail) and what is worth doing today (git, conversation, current code,
  light production checks), prints two tables "When / What / Why / How / Net Value"
  with 5 rows each (major items first), then commits by file name without asking and
  asks one line before push. Use when the user says "/sup", "stand-up", "daily status",
  "what did we do yesterday", "what should we do today". Not an audit or a plan: use
  welcome to open a session with a full brief, goodbye to close one, plan-loop for a
  multi-step plan. Takes 5-10 minutes and runs no tests.
---

# /sup

A stand-up: yesterday, today, commit. Target 5-10 minutes (siblings: `/goodbye` 15-20,
`/plan-loop` 25-30). The usual failure is going too deep; the budgets are the point.

## Precedence

A project's own full `sup` flow wins. `LOCAL.md` in this folder overrides this file.

## Environment

Ask the user with the environment's question tool, otherwise in chat. Session-log locations of
each harness are in `references/conversation-history.toon`. Sub-agents are almost never needed;
if one is, use the cheapest capable model. A missing global copy is installed with
`python .agents/tools/skill_sync.py` (never copies `outputs/` or `LOCAL.md`).

## Budgets

| Step | Limit |
| --- | --- |
| Git | one-day window with `--shortstat`; `git show` for at most 1-2 unclear commits |
| Conversation | tail of the newest session file only |
| Code | about 5 targeted file reads |
| Production | 2-3 light read-only requests; no crawl, Lighthouse or load test |
| Tests | none |

Drop an item whose evidence takes longer than ~30 seconds. A missing row beats a late stand-up.

## Workflow

0. **Copy in** `sup` if the repo has `.agents/skills/` without it (`references/git-history.toon`).
1. **Yesterday.** The previous calendar day, or the latest day with activity (state which date
   you used). Sources: `scripts/git_yesterday.py` / `references/git-history.toon`, then
   `references/conversation-history.toon` for work that never became a commit. Describe
   what changed, not the commit message; merge commits of one piece of work into one row.
2. **Today.** Add current code (`scripts/todo_extract.py`, half-done work) and production
   (`references/production-checks.toon`). Each row needs a reason it is today. Before suggesting
   an apparently open item, grep `MEMORY.toon` and `docs/CHANGELOG.md` for a closure record.
3. **Rank.** With more than 5 candidates, major beats minor (user-visible behaviour, content,
   production, data accuracy, performance over refactors, docs, tests). Fill with marked minor
   rows only if needed. Rubric: `references/prioritization.toon`.
4. **Commit.** Refresh the welcome continuity cache (`.agents/skills/welcome/outputs/context.toon`) if present, commit by file name without
   asking (`scripts/dirty_repos.py`), then ask one line before push (`scripts/push_status.py`).

## Output contract

Two tables and at most three lines, nothing else. Cells about 10 words. Net Value is the
outcome delivered, past tense for Yesterday and future for Today. Render with
`scripts/standup_table.py` from a filled `templates/standup-tables.toon`; save the run with
`--write outputs/standup-YYYY-MM-DD.toon` (TOON by default; `.md` only on request). Column rules and an example in
`references/table-format.toon`.

```
## Yesterday (<date>)
| When | What | Why | How | Net Value |
## Today
| When | What | Why | How | Net Value |
```

The three lines: the date used if shifted, the copy-in note, the commit/push result.

## Edge cases

- Not a git repo: skip the commit, still print the tables.
- No activity found at all: one line "no record found" instead of the Yesterday table.
- Fewer than 5 real rows: do not invent; say how many were found.

## Boundaries

- Every row needs evidence; an invented suggestion is worse than a short table.
- Never write a secret, token or password value into any output.
- Git: stage by name, never `git add -A` (another session's staged files would leak in),
  `--no-verify`, force push or `reset --hard`. Push only after the one-line approval.

## Files

| References (`.toon`) | Load when |
| --- | --- |
| `references/git-history.toon` | steps 0, 1, 4: one-day window, copy-in, cache refresh |
| `references/conversation-history.toon` | step 1: work that never became a commit |
| `references/production-checks.toon` | step 2 |
| `references/prioritization.toon` | step 3, more than 5 candidates |
| `references/table-format.toon` | rendering the tables |


| Templates | Use |
| --- | --- |
| `templates/yesterday-log.toon` | notes on yesterday's commits and session tail |
| `templates/today-plan.toon` | candidates and the chosen 5 |
| `templates/blockers.toon` | blockers, open questions, dirty or unpushed state |
| `templates/standup-tables.toon` | the two 5-row tables; input for `standup_table.py` |
| `templates/production-check.toon` | the 2-3 light production checks and their results |

| Scripts (`--json`, `--selftest`, read-only unless `--write`; tests in `tests/`) | Use |
| --- | --- |
| `scripts/git_yesterday.py` | one-day commit window ranked by size |
| `scripts/todo_extract.py` | TODO/FIXME candidates |
| `scripts/standup_table.py` | render tables; warns unless 5 rows each |
| `scripts/dirty_repos.py` | repos with uncommitted work |
| `scripts/push_status.py` | ahead/behind and remote check |

TOON helpers use the shared codec in the sibling `welcome` skill; install both together.
