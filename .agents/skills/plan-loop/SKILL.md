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

The plan is a plain TOON file in `outputs/`; approval is a question to the user. Do not use any
built-in plan mode: it differs per environment and adds nothing here. The plan-loop outputs are
the only plan record; roles keep no separate plan file.

## Precedence

A project's own full `plan-loop` flow wins over this one. `LOCAL.md` in this folder (role and
plan locations, live-server rules) overrides this file on conflict.

## Inputs

- `$TASK`: the user's task list or goal.
- `$ROLE`: one role for the whole run (`references/naming-standards.toon`, `role_choice`).

## Output contract

All records are `.toon` in `.agents/skills/plan-loop/outputs/` (names in
`references/naming-standards.toon`):

- `plan-research-YYYY-MM-DD.toon` (append-only per day)
- `plan-questions-YYYY-MM-DD-<topic>.toon`
- `plan-implementation-YYYY-MM-DD-<topic>.toon` (one plan per task)
- `brief-YYYY-MM-DD-<topic>-<agent>.toon` (one per sub-agent)
- `plan-closing-YYYY-MM-DD-<topic>.toon`

Plus role-doc fixes, any created skills/tools/tests, commits and a closing summary in chat.

## Budgets

| Stage | Limit |
| --- | --- |
| 1. Role docs | 5-8 fixes; the rest go to the plan's `open_notes` |
| 2. Research | 5 searches, at most 2 sources each |
| 3. Skill/tool/test | one inventory pass per layer, 5 slots each |
| 4-5. Questions + plan | 5 questions in one round, one plan file |
| 6. Delegation | at most 5 sub-agents |
| New files | 15 in total; more needs approval |

If evidence for a stage does not come quickly, mark it "needs verification" and move on.

## Workflow

0. **Bootstrap** `.agents/` if missing (`references/naming-standards.toon`, `bootstrap`).
1. **Role docs.** Pick `$ROLE`, read every file in its folder and fix `AGENT.md` and the
   `.toon` files for accuracy, stale references and missing records. Never rewrite dated
   history. Checklist: `references/naming-standards.toon`, `role_docs`.
2. **Research.** Five searches, one per angle (topic, alternatives, implementation, pitfalls,
   validation) per `references/research-playbook.toon`. Copy `templates/research-notes.toon`
   to the day's research file and fill it with `scripts/research_log.py --add --write`.
3. **Skills, tools, tests** (5 slots each, not a quota). Inventory first; pick, propose an
   update, or create with evidence. Never duplicate a global skill. Rules:
   `references/creation-rules.toon`.
4. **Questions.** Ask the user exactly 5 (scope, design, priority, risk/rollback, definition of
   done), using an ask tool if the environment has one, else plain chat. Draft them in
   `templates/question-set.toon` with a recommended default each; save answers there. Wait.
5. **Plan.** `scripts/plan_scaffold.py --write` creates the plan from
   `templates/implementation-plan.toon`; fill the sections in `references/plan-format.toon`.
   Any external path needs a live smoke test. Run `scripts/plan_lint.py`, summarise in chat and
   ask "Approve and implement / Request changes / Cancel". Implement nothing before approval.
6. **Delegate.** Split the work into disjoint file scopes and give each to the cheapest
   adequate model (a sub-agent if the environment offers one; else do it yourself). Every brief
   comes from `scripts/brief_builder.py` (shape: `templates/subagent-brief.toon`) and carries a
   "do not touch these paths" block. Skip delegation when the job fits one file and one pass.
   Contract: `references/delegation-model.toon`.
7. **Verify.** A sub-agent's "done" is not evidence. Run `scripts/subagent_scope_check.py`,
   read the changed files, run the tests or lint, confirm the done criterion.
8. **Close.** Exactly 5 evidenced next tasks, commit, fill `templates/closing-summary.toon`
   and print Completed / Blocked / Next 5. Stop conditions: `references/delegation-model.toon`.

## Boundaries

- Git: stage files by name, never `git add -A`, `--no-verify`, force push or `reset --hard`;
  commit without asking, ask one line before any push.
- Never record secrets, tokens or personal data in research or plans; report the risk instead.
- Do not overwrite an existing skill, tool or test; propose an update.
- Write only under `.agents/`, never to a local `.claude/`.

## Files

| References (`.toon`) | Use |
| --- | --- |
| `references/naming-standards.toon` | names, locations, bootstrap, role choice, role-doc checklist |
| `references/research-playbook.toon` | 5 angles, source ladder, recording and routing of findings |
| `references/creation-rules.toon` | skill / tool / test slot decisions and rules |
| `references/plan-format.toon` | plan sections, writing rules, worked example |
| `references/delegation-model.toon` | model tiers, brief blocks, verification, closing, stop conditions |

| Templates (`.toon`) | Used in |
| --- | --- |
| `templates/research-notes.toon` | Stage 2 research file |
| `templates/question-set.toon` | Stage 4 questions and answers |
| `templates/implementation-plan.toon` | Stage 5 plan (via `plan_scaffold.py`) |
| `templates/subagent-brief.toon` | Stage 6 briefs (via `brief_builder.py`) |
| `templates/closing-summary.toon` | Stage 8 closing record |

| Scripts (`--json`, `--selftest`, read-only unless `--write`) | Use |
| --- | --- |
| `scripts/research_log.py` | fill research rows, check there are exactly 5 |
| `scripts/plan_scaffold.py` | create the plan file from the template |
| `scripts/plan_lint.py` | sections, row counts, placeholders, secrets before approval |
| `scripts/brief_builder.py` | render a sub-agent brief |
| `scripts/subagent_scope_check.py` | fail if an agent changed files outside its scope |

`tests/` holds one pytest file per script (`python -m pytest skills/plan-loop/tests -q`). The
TOON helpers use the shared codec in the sibling `welcome` skill, so install both together.
