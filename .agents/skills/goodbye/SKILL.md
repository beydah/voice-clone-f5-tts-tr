---
name: goodbye
description: >
  General-purpose session-closing tour, the opposite of /welcome. Triggers on
  "/goodbye", "wrap up", "end of session". Scans and
  improves MEMORY.toon files, rules in AGENT.md / AGENTS.md / CLAUDE.md, and docs
  under .agents/ and docs/; suggests 5 unused-but-useful skills from the
  session; gives 5 concrete context/prompt-engineering tips; proposes 5 tasks
  for tomorrow; commits uncommitted changes without asking (never `git add -A`)
  and asks only before push. Target time 15-20 minutes. Not tied to any
  project-specific tooling; works in any repo.
---

# /goodbye — General Repo Closing Tour

The mirror image of `/welcome`: close a session so that the next one (yours or
someone else's) does not start cold. **No project-specific toolchain is
required**; it works in any repo and stack.

## Harness compatibility

| Harness | Detection | Notes |
| --- | --- | --- |
| Claude Code | `.claude/` dir, `Skill` tool, "available skills" list in the system prompt | Ask with `AskUserQuestion`; sub-agents via `Agent` (`haiku` / `sonnet` / `opus`) |
| Codex | `.codex/` dir, Codex tool list | Its ask tool; model ladder `sol` / `terra` / `luna` |
| Antigravity / Gemini | `.antigravity/` dir, its workflow list | Its ask tool; `flash_lite` / `flash` / `pro` |

This tour rarely needs sub-agents; if you use any, at most 5.

## Global install

If this skill is not installed in the current harness's global dir
(`~/.claude/skills`, `~/.codex/skills`, `~/.gemini/antigravity/skills`, or
`~/.agents/skills`), copy `.agents/skills/goodbye/` from the repo (`SKILL.md`
and `references/`; never `outputs/` or `state/`), or run
`python .agents/tools/skill_sync.py --install-global` if that tool supports it.
Report it in one line. There is no automatic sync afterwards: if you change the
file, copy it to every location. The canonical source is the repo's
`.agents/skills/goodbye/SKILL.md`.

## Precedence and LOCAL.md

If the project has its own full `.agents/skills/goodbye/SKILL.md` defining a
different flow, that project-specific flow is **more specific and wins**.

If `LOCAL.md` exists in this skill folder, read it too; on conflict LOCAL.md
wins. The canonical `SKILL.md` and `references/` are copied verbatim into every repo; repo-specific
rules live only in `LOCAL.md`, never in a hand-customised `SKILL.md`.

## Budgets (do not exceed)

Target **15-20 minutes**. This is a closing tour, not an audit.

| Step | Limit |
| --- | --- |
| Doc scan | At most ~15 files, targeted reads. Do not walk all of `docs/**`. |
| Doc fixes | At most **5-8 concrete fixes**; the rest are reported as "left open". |
| Skills / tips / tasks | Exactly 5 items each. |
| Conversation history | This session's own context is enough; do not scan old session files. |
| Tests | **Do not run any.** This skill never runs tests. |

If evidence for an item is not found within 30 seconds, drop the item. If a
ceiling is hit, report the rest as "handed off"; do not stretch the tour.

Sibling ceilings: `/sup` 5-10 min, `/goodbye` 15-20 min, `/plan-loop` 25-30 min.

## Order and why

Doc improvement and feedback come **before the git commit**: the committed
state must include this session's fixes. The commit is last and **needs no
approval**; only push asks, since it is the one action that changes shared
state.

---

## Step 1 — Doc scan and improvement

Check these files/dirs (read if present; skip silently if absent, meaning the
project does not use that structure; never invent):

| Source | Scope |
| --- | --- |
| `MEMORY.toon` (repo root and subdirs, including `.agents/**/MEMORY.toon`) | accumulated project/role memory |
| `AGENT.md`, `AGENTS.md`, `CLAUDE.md`, `.claude/CLAUDE.md` | agent rules |
| `.agents/**/*.md` (roles, tool READMEs; not logs) | agent-specific docs |
| `docs/**/*.md` | general project docs |

For each file check three things:

1. **Stale/wrong information** — does it contradict something that changed
   this session (a deleted tool still referenced, a changed command/path/API
   still in its old form, a finished TODO still open)? Evidence is code/git
   state; never change anything without evidence.
2. **Contradiction** — do two files (e.g. `AGENT.md` vs `MEMORY.toon`, or two
   role files) state conflicting rules or facts on the same topic? If it is
   unclear which is right, **do not fix; report as `needs_review` and ask the
   user**. The `/welcome` "forbidden" boundary applies here too: do not
   reinterpret decision/requirement text and do not write an open decision as
   closed.
3. **Missing but important information** — did the session produce something
   costly to rediscover (a gotcha, a "why we did it this way", a new
   tool/skill/rule) that is not written anywhere? Add it to the most suitable
   existing file (do not invent new files; follow the `MEMORY.toon` format).

Allowed/forbidden limits are the same as `/welcome`: verifiable factual
corrections are allowed; deleting sections, rewriting, interpreting decisions,
or adding secrets/environment values is forbidden. Read
`references/rules-and-docs-sweep.md` for the scan list and procedure, and
`references/memory-hygiene.md` when touching any `MEMORY.toon`.

List every edit in the hand-off summary as
`file:line — before -> after — reason`. Do not open a separate log file (the
old `.claude/goodbye/docs-changes.toon` path is abandoned).

If no MEMORY.toon / AGENT.md / .agents / docs structure exists, report "no
structure, skipped"; do not invent.

---

## Step 2 — 5 useful skills that were not used

**First detect which agent harness you are in** (see Harness compatibility);
the suggestions must be specific to it, not generic.

Then look at **that harness's own native skill/plugin/command inventory**. In
Claude Code this is the "available skills" list in the session-start system
reminder (built-in slash commands + installed plugin skills; these are NOT
`.agents/skills/**`). **Do not copy that list into this file**: inventories
change per version and any copy goes stale. Always read candidates from the
session's own reminder; it is the only source. Review this session's
conversation (file edits, research, tests, docs, planning, review, deploy...)
and pick exactly five native skills that genuinely fit at least one of those
jobs but were **never invoked in this session**.

Project-specific pattern files under `.agents/skills/**` (other than this
skill) are OUT of scope: they are the project's own convention docs, not
"skills" in this sense. Only if the harness's native inventory has no suitable
candidate (not even five), you may add a repo `.agents/skills/**` file, but
label it explicitly as a "project pattern", never as a native skill.

No generic suggestions. Each item: skill (with harness), the concrete moment it
would have helped, and how to trigger it. Fewer than five true fits means
report fewer. Read `references/skill-suggestion-guide.md` for the procedure and
item format.

---

## Step 3 — Context/prompt engineering: 5 concrete tips

Read the session from the angle of how the user instructs the agent. Look for:
vague/low-context requests (moments the agent had to assume), needless
repetition (the same information supplied several times), too much work in one
request (could have been split), a turn lost to a clarifying question, and the
opposite: things done well (see what worked, not only what failed).

Give exactly five tips, each with an observation (concrete moment), why it
matters, and a rephrased suggestion. Constructive, not judgmental. Read
`references/prompt-engineering-tips.md` for the habit catalogue and format.

---

## Step 4 — 5 tasks for tomorrow

Give exactly **five** suggestions, drawn from today's conversation (unfinished
work, "I'll look later" topics, unresolved problems) and repo state
(uncommitted changes, TODO/FIXME comments, items that landed in `needs_review`
in Step 1). Each:

- **What** — one sentence starting with an action verb.
- **Evidence** — a moment in this session or `file:line`.
- **Why tomorrow** — why it was not finished/started today.

No generic task without concrete evidence; if five real items do not exist,
write fewer and say how many you found.

If the same problem was found repeating a **3rd time** in Step 2 or 3 (this
session or in `MEMORY.toon` entries), an item that turns it into a permanent rule
or skill update **must** be in this list.

**Cross-check an apparently open task before suggesting it.** Its text may be
stale: `grep` `MEMORY.toon` and `docs/CHANGELOG.md` (if any) for the same topic;
if a closure record exists, do not suggest it.

---

## Step 4b — Continuity cache (only if `.agents/skills/welcome/` exists)

If `.agents/skills/welcome/` does not exist, skip. Otherwise, right before the
commit, **overwrite** (never append) `.agents/skills/welcome/state/context.toon`.
On its next run `/welcome` compares the SHA here with `git rev-parse HEAD` to
brief a returning user; without the file the briefing falls back to git log
alone.

```toon
HEAD: "<current SHA>"
Date: "<YYYY-MM-DD>"
Mode: returning
Role: "<active role>"
summary: []
latest: []
open: []
```

Keep the cache local and ignored. Never write secrets into it.

---

## Step 5 — Git commit and (if any) push

Full procedure and hand-off template: `references/commit-and-handoff.md`.

```bash
git status --porcelain
```

**No uncommitted changes:** report "nothing to commit" and move on.

**Otherwise:**

1. Summarise changed files with `git status` / `git diff`, and **show which
   files will be staged and the proposed commit message**.
2. The message summarises this session's work (what changed, why), in the style
   of the project's `git log` (and the repo's `AGENTS.md`/`CLAUDE.md` message
   rules).
3. **Commit directly without asking.** A commit is local and reversible;
   waiting for approval only slows the tour (same rule as `/sup`). Stage only
   relevant, reviewed files **by name**; never `git add -A`; never add likely
   secret/credential files. In a shared repo another session may have staged
   files at the same time: read `git status` before committing and take only
   your own.
4. After the commit check for a remote:
   ```bash
   git remote -v
   ```
   If a remote exists, **ask one line only for the push**: it is the one
   outward-facing action that changes shared state. If none, do not ask. If the
   current branch has no upstream, tell the user and get approval before
   pushing with `-u`.
5. Never use destructive or hook-skipping commands: `--no-verify`, `--force`,
   `reset --hard`, `rebase -i`. If a pre-commit hook fails, find the cause, fix
   it, retry; do not bypass.

---

## Hand-off

Order of the chat summary:

```
## Doc improvements
[number fixed + remaining needs_review, or "no structure"]

## 5 skills you could have used today
[skill / when it would have helped / how to trigger]

## Context/prompt engineering — 5 tips
[observation / why it matters / suggestion]

## 5 tasks for tomorrow
[what / evidence / why tomorrow]

## Git
[commit status, hash + message; push status]
```

---

## Stop conditions

- A doc fix would change a product decision or requirement text.
- A finding contains a secret, token, password or `.env` value: never write the
  value into any output, log or report; report only the file name and the risk.
- Push approval has not arrived yet (commit needs none).
- The project defines its own `/goodbye`-like closing tour: prioritise it; do
  not run this generic flow again.

**Never write to a local `.claude/`.** Skill, plan, report and log outputs go
only under `.agents/`; `.claude/` is Claude Code's own configuration. Global
skills live in the harness's global dir (e.g. `~/.claude/skills/`).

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
| `templates/session-report.toon` | Hand-off: the full chat summary skeleton. |
| `templates/memory-entry.toon` | Step 1: dated, append-only `MEMORY.toon` entry. |
| `templates/tomorrow-tasks.toon` | Step 4: the 5 evidence-backed tasks for tomorrow. |
| `templates/skill-suggestions.toon` | Step 2: the 5 unused-but-useful skills with moment and trigger. |
| `templates/commit-message.toon` | Step 5: commit message skeleton. |

## Scripts

Stdlib Python in `scripts/`. Each supports `--json` (with a `status` field) and `--selftest`; they are read-only unless `--write` is passed.

| Script | Use when |
| --- | --- |
| `scripts/memory_append.py` | Step 1: append a dated entry to `MEMORY.toon` (`--write`); refuses secrets. |
| `scripts/docs_link_check.py` | Step 1: find broken relative links in Markdown docs. |
| `scripts/uncommitted_scan.py` | Step 5: list uncommitted files per repo, flag risky ones, give a by-name staging list. |
| `scripts/tomorrow_tasks.py` | Step 4: draft tasks from open TASKS items and TODO/FIXME markers; `--summary [--since midnight]` (Step 4b) prints the `Latest work` block for the continuity cache. |
| `scripts/_toon.py` | Vendored copy of the kit's TOON codec (`tools/_toon.py`); keep identical, do not edit here. |

## Structured outputs

Use TOON for reusable records and reports. Fill the matching template with verified values. Keep native formats for executable configs, web pages, media, public copy and protocol files. Read older Markdown reports when resuming. Preserve local overrides.

- Templates: `templates/commit-message.toon`, `templates/memory-entry.toon`, `templates/session-report.toon`, `templates/skill-suggestions.toon`, `templates/tomorrow-tasks.toon`
- References: `references/commit-and-handoff.md`, `references/memory-hygiene.md`, `references/prompt-engineering-tips.md`, `references/rules-and-docs-sweep.md`, `references/skill-suggestion-guide.md`
