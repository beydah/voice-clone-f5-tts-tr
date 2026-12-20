---
name: plan-loop
description: >
  Prepares, plans and then manages execution of a task or feature list in seven bounded
  stages: refresh the active role's docs, run 5 web searches, choose or create up to 5
  skills / 5 tools / 5 tests, ask 5 clarifying questions, write one implementation-plan
  file for approval, then delegate to at most 5 sub-agents on a cheap-first model ladder
  and verify their work yourself. Use when the user appends "/plan-loop", or says "plan
  this out", "prepare and plan these tasks", "make an implementation plan". Not for a
  quick status (use sup), opening a session (welcome) or closing one (goodbye). Works
  the same in every harness and never uses a built-in plan mode. Writes to
  `.agents/skills/plan-loop/outputs/`; bootstraps `.agents/` if missing.
---

# /plan-loop

Turn a task list into an approved plan, then act as the manager who delegates and verifies.
Target time 25-30 minutes (siblings: `/sup` 5-10, `/goodbye` 15-20).

The skill writes a plain plan file and asks for approval with the harness's ask tool. It does
not use Claude Code Plan Mode, Codex plan mode or Antigravity's plan-approval flow: they differ
per harness and add cost without adding anything here.

## Precedence

A project's own full `plan-loop` flow wins over this one. `LOCAL.md` in this folder (role and
plan locations, live-server rules) overrides this file on conflict.

## Harnesses

| Harness | Ask tool | Model ladder (cheap -> strong) |
| --- | --- | --- |
| Claude Code | `AskUserQuestion` (4 questions per call) | `haiku` / `sonnet` / `opus` |
| Codex | its ask tool, else a chat question | `sol` / `terra` / `luna` |
| Antigravity / Gemini | its ask tool, else a chat question | `flash_lite` / `flash` / `pro` |

Cursor and MiniMax Code read `~/.claude/skills`, `~/.codex/skills` and `~/.agents/skills`;
OpenBot imports skills as zip files. If this skill is missing from the global skill folder,
install it with `python .agents/tools/skill_sync.py` (never copy `outputs/` or `state/`) and
mention it in one line.

## Inputs

- `$TASK`: the user's task list or goal.
- `$ROLE`: one role for the whole run (rules in `references/naming-standards.md`).

## Output contract

- `outputs/plan-research-YYYY-MM-DD.toon` (append-only per day) and
  `outputs/plan-implementation-YYYY-MM-DD-<topic>.toon` (one plan per run).
- Role-doc fixes, any created skills/tools/tests, commits, and a closing summary in chat.
- All paths follow `references/naming-standards.md`; read it before creating a file or folder.

## Budgets

| Stage | Limit |
| --- | --- |
| 1. Role docs | 5-8 fixes; the rest go to the plan's "Open Notes" |
| 2. Research | 5 searches, at most 2 sources each |
| 3-5. Skill/tool/test | one inventory pass per layer |
| 6. Questions + plan | 5 questions in one round (two if the tool takes 4), one plan file |
| 7. Delegation | at most 5 sub-agents |
| New files | 15 in total; more needs approval |

If evidence for a stage does not come quickly, mark it "needs verification" and move on.

## Workflow

0. **Bootstrap** `.agents/` if missing (`references/naming-standards.md`, Stage 0).
1. **Role docs.** Pick `$ROLE`, then check and fix its `AGENT.md` and `.toon` files for
   accuracy, stale references and missing records. Never rewrite dated history. Checklist in
   `references/naming-standards.md`.
2. **Research.** Five searches, one per angle: topic, alternatives, implementation, pitfalls,
   measurement. Read `references/research-playbook.md` first. No project writes, no secrets,
   summarise in your own words.
3. **Skills, tools, tests** (5 slots each, not a quota). Per slot: existing is enough -> pick it;
   incomplete -> propose an update in the plan; nothing exists -> create it, but only with
   evidence. Inventory the project first and never duplicate a global skill. Read
   `references/creation-rules.md` before creating anything.
4. **Questions.** Ask exactly 5: scope, design choice, priority/dependency, risk/rollback,
   definition of done. Wait for answers.
5. **Plan.** Write the plan file with `scripts/plan_scaffold.py`, filling the sections in
   `references/plan-template.md`. The verification plan needs a live smoke test for any external
   path: a mocked test proves only the chain logic. Run `scripts/plan_lint.py`, summarise in chat
   and ask "Approve and implement / Request changes / Cancel". Do not implement before approval.
6. **Delegate.** You are the manager. Split the work into disjoint scopes, give each to the
   cheapest adequate model, and put a "do not touch these paths" block in every brief
   (`scripts/brief_builder.py`). Skip delegation when the job fits one file and one pass. Have
   visual checks reported as text. Contract: `references/delegation-model.md`.
7. **Verify.** A sub-agent's "done" is not evidence. Run `scripts/subagent_scope_check.py`, read
   the changed files, run the tests or lint, confirm the done criterion.
8. **Close.** Suggest exactly 5 evidenced next tasks, commit, print Completed / Blocked / Next 5.
   Details and stop conditions: end of `references/delegation-model.md`.

## Boundaries

- Git: stage files by name, never `git add -A`, `--no-verify`, force push or `reset --hard`;
  commit without asking, ask one line before any push.
- Never record secrets, tokens or personal data in research or plans; report the risk instead.
- Do not overwrite an existing skill, tool or test; propose an update.
- Write only under `.agents/`, never to a local `.claude/`.

## Files

| Templates | Use |
| --- | --- |
| `templates/research-notes.toon` | Stage 2 record of the 5 searches |
| `templates/question-set.toon` | the 5 questions with recommended defaults |
| `templates/implementation-plan.toon` | plan skeleton (filled by `plan_scaffold.py`) |
| `templates/subagent-brief.toon` | per-agent scope, forbidden paths, done criterion |
| `templates/closing-summary.toon` | Completed / Blocked / Next 5 plus commits |

| Scripts (`--json`, `--selftest`, read-only unless `--write`) | Use |
| --- | --- |
| `scripts/research_log.py` | append findings, check there are exactly 5 |
| `scripts/plan_scaffold.py` | create the plan file from the template |
| `scripts/plan_lint.py` | sections, row counts, placeholders, secrets before approval |
| `scripts/brief_builder.py` | render a sub-agent brief |
| `scripts/subagent_scope_check.py` | fail if an agent changed files outside its scope |

Reusable records are TOON; keep native formats for configs, pages and media. The TOON helpers
use the shared codec in the sibling `welcome` skill, so install both together.
