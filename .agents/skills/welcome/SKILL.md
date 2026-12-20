---
name: welcome
description: >
  Session opener for any repo. Detects first-time vs returning use. First time it secures
  a git baseline, bootstraps `.agents/`, audits the AI config (AGENTS.md, CLAUDE.md,
  GEMINI.md, skills) and adopts a role. Returning it reads the continuity cache, role
  files, skill outputs and Claude Code / Codex / Antigravity session logs, prints a
  "where were we" brief, makes at most 5 role-file fixes and proposes 3 next tasks. Use
  when the user types "/welcome" or "/welcome <role>", or says "where were we",
  "continue where we left off", "what was unfinished", "warm up on this repo". Not for a
  daily yesterday/today table (use sup), closing a session (goodbye) or planning new work
  (plan-loop).
---

# /welcome

One entry point for starting work in a repo: set things up on a first visit, or resume from
traces on a return. Works in any stack. `/welcome <role>` takes a free-form role
(`01_product-manager`, `QA`, `frontend dev`).

## Precedence

`LOCAL.md` in this folder overrides this file; a more specific project onboarding skill wins
over this flow; the repo's `AGENTS.md` / `CLAUDE.md` boundaries always apply.

## Harnesses

| Action | Claude Code | Codex | Antigravity / Gemini |
| --- | --- | --- | --- |
| Ask the user | `AskUserQuestion` | its ask tool or a chat question | chat question |
| Parallel read-only scans | `Agent` (Explore) | sequential | sequential |
| Global skills dir | `~/.claude/skills/` | `~/.codex/skills/` | `~/.gemini/antigravity/skills/` |
| Session logs | `~/.claude/projects/<encoded-cwd>/*.jsonl` | `~/.codex/sessions/**` | `~/.gemini/antigravity/brain/**` |

Cursor and MiniMax Code read `~/.claude/skills`, `~/.codex/skills` and `~/.agents/skills`;
OpenBot imports skills as zip files. Install a missing global copy with
`python .agents/tools/skill_sync.py` (not `LOCAL.md`, `outputs/` or `state/`) and report it in
one line. Produce briefs as text; never rely on a built-in plan mode. Log formats:
`references/session-sources.md`.

## Workflow

0. **Scope and mode.** Root = `git rev-parse --show-toplevel` (or the named sub-repo); print it
   first. Decide first-time vs returning with `scripts/first_time_detect.py` (rules in
   `references/returning-brief-template.md`).
1. **Git safety, before any write.** No git: stack-appropriate `.gitignore` (at least `.env*`),
   `git init`, check for secrets and build output, commit `chore: baseline commit`. Git present:
   read the last 3 commits and `git status --porcelain`; flag later edits as "on top of
   uncommitted work". Never stash, reset or commit the user's work.

**Path A, first time** (`references/first-time-setup.md`):

- A1 Detect the project from manifests, surface counts and README/docs.
- A2-A3 Create only the missing `.agents/` parts
  (`scripts/agents_bootstrap.py --root . --role <NN_role> --write --json`, never overwrites); fix
  only broken links and facts that contradict code, logging each in `outputs/docs-changes.toon`.
- A4 Audit the AI config: `references/ai-config-audit.md`, `scripts/ai_config_audit.py`.
- A5 Adopt the role last so it does not bias the analysis; ask when ambiguous, never pick a
  default (`references/role-files-guide.md`).
- A6 Propose 3 codebase + 3 AI-config tasks with evidence, then write the cache and report.

**Path B, returning** (`references/returning-brief-template.md`):

- B1 Repo traces in order: continuity cache vs HEAD, last report, role files, skill outputs,
  uncommitted work (`scripts/continuity_scan.py`).
- B2 Harness session logs for this root, last 3 days, best effort; a missing folder is fine.
- B3 Print the brief and the one item to resume first (recent, unblocked, half done).
- B4 At most 5 bounded role-file fixes; `MEMORY.toon` is append-only.
- B5 Propose 3 next tasks and ask which to start.

## Output contract

- `state/context.toon`: HEAD SHA, date, mode, role, 10-line summary (sup and goodbye refresh it).
- `outputs/report-YYYY-MM-DD.toon`: this run's report; `outputs/docs-changes.toon`: append-only
  docs edit log.
- Chat: `Scope · Mode · Role`, then Git, Where we were, Open tasks, Setup done, Role fixes, Next
  3 tasks; omit empty sections. Every proposal has What / Evidence (`file:line`) / Done when /
  Risk; no evidence, no proposal.

## Stop and ask

- The role is ambiguous or unmatched.
- A fix would change a product decision, requirement or rationale.
- Git would be initialised on top of a large body of uncommitted work.
- Backend, auth or deploy behaviour would have to be assumed.

## Boundaries

- Secrets, tokens, passwords and `.env` values are never copied anywhere; report file and risk.
- Git: stage by name, never `git add -A`, `--no-verify`, force push, `reset --hard`, or push
  without asking. Verify with `git log -1 --oneline`.
- Do not close or rewrite tasks beyond the B4 fixes.
- Never write into a local `.claude/`; skills live in `.agents/skills/` and the global dirs.

## Files

| Templates | Use |
| --- | --- |
| `templates/role-skeleton.toon` | the five role files, rendered by `agents_bootstrap.py --role` |
| `templates/setup-audit.toon` | Path A setup and audit record |
| `templates/docs-changes.toon` | docs edit log |
| `templates/where-were-we-brief.toon` | Path B brief |
| `templates/context-cache.toon` | `state/context.toon` |

| Scripts (`--json`, `--selftest`, read-only unless `--write`) | Use |
| --- | --- |
| `scripts/first_time_detect.py` | mode and cache freshness |
| `scripts/agents_bootstrap.py` | missing `.agents/` folders and role files |
| `scripts/ai_config_audit.py` | AGENTS.md / CLAUDE.md / settings audit |
| `scripts/continuity_scan.py` | dirty files, open tasks, unlinked plans |
| `scripts/_toon.py` | vendored kit TOON codec; keep identical, do not edit |
