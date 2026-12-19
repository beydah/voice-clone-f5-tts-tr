---
name: sup
description: >
  Daily stand-up tour. Triggers on "/sup", "stand-up", "daily status", "what did
  we do yesterday and what should we do today". Reconstructs what was done yesterday (git history +
  conversation history) and what can be done today (git + conversation + current
  code + production if any), then prints two short tables in chat, both with the
  columns "When / What / Why / How / Net Value", exactly 5 rows each (major items
  win over minor ones when there are more than 5 changes). Finally commits any
  uncommitted changes without asking (never `git add -A`) and asks one line only
  before push. Copies itself into a repo that uses `.agents/skills/` but lacks
  `sup`. A 5-10 minute tour: it does NOT produce deep audits, full test runs or
  large refactor proposals; use `/welcome`, `/plan-loop` or `/goodbye` for those.
---

# /sup — Daily Stand-Up Tour

Just a stand-up: **what happened yesterday, what to do today, then commit.**
Target time **5-10 minutes**. The most common mistake with this skill is going
too deep; the budgets below are rules, not suggestions.

## Harness compatibility

| Harness | Conversation history | Ask tool | Sub-agents |
| --- | --- | --- | --- |
| Claude Code | `~/.claude/projects/<encoded-cwd>/*.jsonl` | `AskUserQuestion` | `Agent` (`haiku` / `sonnet` / `opus`) |
| Codex | its local session files (tail only) | its ask tool | `sol` / `terra` / `luna` |
| Antigravity / Gemini | its local session/brain files (tail only) | its ask tool | `flash_lite` / `flash` / `pro` |

This tour almost never needs sub-agents; if any, at most 5.

## Precedence and LOCAL.md

If the project has its own full `.agents/skills/sup/SKILL.md` defining a
different flow, that project-specific flow is **more specific and wins**.

If `LOCAL.md` exists in this skill folder, read it too; on conflict LOCAL.md
wins. The canonical `SKILL.md` and `references/` are copied verbatim into every repo; repo-specific
rules live only in `LOCAL.md`, never in a hand-customised `SKILL.md`.

## Budgets (do not exceed)

| Step | Limit |
| --- | --- |
| Git history | One-day window + `--shortstat`. `git show` per commit only for 1-2 commits whose meaning is unclear. |
| Conversation history | Tail (`tail`) of the newest session `.jsonl`, not the whole file. |
| Code review | At most ~5 files, targeted reads. No full directory scan. |
| Production check | At most 2-3 light requests (status code, counter, home page). No full-site crawl, Lighthouse or load test. |
| Tests | **Do not run any.** This skill never runs tests. |

If evidence for an item is not found within 30 seconds, drop it and move on. A
missing row beats a late stand-up.

Sibling ceilings: `/sup` 5-10 min, `/goodbye` 15-20 min, `/plan-loop` 25-30 min.

---

## Step 0 — Global install and copy into the working repo

1. **Global install.** If `sup` is not installed in the current harness's
   global dir (`~/.claude/skills`, `~/.codex/skills`,
   `~/.gemini/antigravity/skills`, `~/.agents/skills`), copy
   `.agents/skills/sup/` from the repo (`SKILL.md` and `references/`; never
   `outputs/` or `state/`), or run
   `python .agents/tools/skill_sync.py --install-global` if that tool supports
   it.
2. **Repo copy.** If the working directory has `.agents/skills/` but no `sup/`
   under it, copy the global `sup/SKILL.md` and `references/` to `.agents/skills/sup/`
   (the canonical source, if no global copy exists, is the main workspace's
   `.agents/skills/sup/SKILL.md`). Say it in one line ("`sup` skill added to
   this repo").

If `.agents/skills/` does not exist at all, **do not create the folder
structure**: that repo does not use the pattern; skip silently.

## Step 1 — What was done yesterday

### Sources

1. **Git history (primary).** For the working repo and any sub-project repos,
   a one-day window with `--shortstat`. Commands, variants and the cross-repo
   loop: `references/git-history-recipes.md`.
2. **Conversation history (secondary).** Tail of the newest session file per
   harness; catches work that never became a commit (research, live changes,
   decisions). Locations and cheap reading: `references/conversation-history-sources.md`.

### Definition of "yesterday"

The previous calendar day. If there was no activity that day, go back to **the
latest day with activity** and state which date you used in the output
("no activity yesterday; Sept 1 used as baseline").

### Major vs minor

With more than 5 changes, pick the **major** ones (user-visible behaviour, new
content, production fixes, data-accuracy or performance fixes); refactors, docs,
tests and formatting are minor. Rubric and tie-breaking:
`references/prioritization-rubric.md`.

Do not copy commit messages verbatim; write **what changed**. Several commits
of the same work merge into one row. **Net Value** is the outcome delivered
("discount info became reliable"), not which file changed.

## Step 2 — What can be done today

In addition to Step 1's sources:

3. **Current code.** Work left half-done yesterday, `TODO`/`FIXME`, obvious gaps.
4. **Production (if any).** Any error, gap, defect, performance issue or
   upcoming problem, within the budget. Safe read-only checks:
   `references/production-checks.md`.

Every row needs an answer to **why today**: left half-done yesterday, failing
in production, blocking the next job. No answer means it is not a row.

**Cross-check an apparently open task/TASKS item before suggesting it.** Its
text may be stale (e.g. a "meta description missing" item looked open though it
had been closed weeks earlier). `grep` `MEMORY.toon` and `docs/CHANGELOG.md` (if
any) for the same topic; if a closure record exists, do not suggest it; note
the staleness in one line.

Aim for **5 major rows**. If fewer than 5 major exist, fill with minor rows and
mark them as minor in the table. **Write no row without evidence**: an invented
suggestion is worse than a short table.

## Step 3 — Commit and push

0. **Continuity cache (only if `.agents/skills/welcome/` exists).** Before
   committing, **overwrite** `.agents/skills/welcome/state/context.toon` in the
   `/goodbye` Step 4b format (HEAD SHA + yesterday/today summary + open items);
   `/welcome` reads continuity from this file. Never write secrets; keep this cache local and ignored. Skip if the folder does not exist.
1. If `git status --porcelain` is non-empty, **commit directly without
   asking.** The message describes the work done (see the repo's
   `AGENTS.md`/`CLAUDE.md` for message rules). A commit is local and
   reversible; waiting for approval only slows the tour. Stage files by name;
   never `git add -A`.
2. If `git remote -v` is non-empty, **ask one line only for the push**; push if
   approved. If not approved, the commit stays; that is fine.
3. Sub-project repos (nested repos such as `~/projects/<repo>`) are handled in their own git
   separately; push approval is asked separately for each that has a remote.

Push is the outward-facing action that changes shared state; only it needs
approval. The commit is always automatic.

---

## Output

Print **only two tables + at most three lines of text** in chat. No long
paragraphs, no bullet-by-bullet explanations: anything outside the tables
defeats the purpose. Keep cells short (about 10 words max) or the table becomes
unreadable in a terminal.

```
## Yesterday (<date>)

| When | What | Why | How | Net Value |
| --- | --- | --- | --- | --- |
| 5 rows |

## Today

| When | What | Why | How | Net Value |
| --- | --- | --- | --- | --- |
| 5 rows |
```

Column rules, tense conventions and a full example: `references/table-format.md`.
Net Value is a business outcome, in past tense for Yesterday and future for Today.

Below the tables, at most three lines: the date used (if yesterday was
shifted), the Step 0 note if the skill was copied, and the commit/push result.

## Stop conditions

- Not a git repo: skip Step 3, still produce the tables.
- No activity yesterday and no earlier day to fall back to: do not leave the
  "Yesterday" table empty; write one line "no record found" and go straight to
  "Today".
- If 5 real rows do not exist, do not invent; say in one line how many were found.
- Content that looks like a secret/token/password: never write the value into any output.
- This skill is **not an audit tool**: for a broad docs/code/AI-config audit
  use `/welcome`, for session closing `/goodbye`, for a multi-step plan
  `/plan-loop`. Do not duplicate their work here.

**Never `git add -A`.** In a shared repo another session may have staged files
at the same time; `git commit` takes the whole index, while `git add <file>`
does not set scope. Read `git status --porcelain` before committing and stage
only your own files by name. After committing, confirm it landed with
`git log -1 --oneline`; do not trust command output (git maintenance errors
like `fatal: renaming pack` do not break the commit but look as if they did).

## Templates

Fill-in files in `templates/`.

| File | Use when |
| --- | --- |
| `templates/standup-tables.toon` | Output: the two 5-row tables. |
| `templates/yesterday-log.toon` | Step 1: working notes for yesterday's commits and session tail. |
| `templates/today-plan.toon` | Step 2: candidate items and the chosen 5. |
| `templates/blockers.toon` | Step 2-3: blockers, waiting-on-user questions and dirty/unpushed state. |
| `templates/standup.json` | Machine-readable stand-up; input for `standup_table.py`. |

## Scripts

Stdlib Python in `scripts/`. Each supports `--json` (with a `status` field) and `--selftest`; they are read-only unless `--write` is passed.

| Script | Use when |
| --- | --- |
| `scripts/git_yesterday.py` | Step 1: one-day commit window ranked by size. |
| `scripts/standup_table.py` | Output: render both tables from `standup.json` (warns unless 5 rows each). |
| `scripts/dirty_repos.py` | Step 3: find repos with uncommitted work under a workspace root. |
| `scripts/todo_extract.py` | Step 2: TODO/FIXME markers as candidate items. |
| `scripts/push_status.py` | Step 3: ahead/behind and remote check to decide the one-line push question. |

## Structured outputs

Use TOON for reusable records and reports. Fill the matching template with verified values. Keep native formats for executable configs, web pages, media, public copy and protocol files. Read older Markdown reports when resuming. Preserve local overrides.

- Templates: `templates/blockers.toon`, `templates/standup-tables.toon`, `templates/standup.json`, `templates/today-plan.toon`, `templates/yesterday-log.toon`
- References: `references/conversation-history-sources.md`, `references/git-history-recipes.md`, `references/prioritization-rubric.md`, `references/production-checks.md`, `references/table-format.md`
\nTOON helpers use the shared codec in the sibling welcome skill. Install both together.\n