---
name: plan-loop
description: >
  Seven-stage preparation and execution loop for a task or feature list: improve
  the role docs, run 5 web searches, pick or create 5 skills / 5 python tools /
  5 tests, ask 5 clarifying questions, write one implementation-plan file, then
  (after approval) delegate to at most 5 sub-agents on a model ladder and verify
  their output yourself. Provider-agnostic: never uses Claude Code Plan Mode,
  Codex plan mode or Antigravity's plan-approval flow. The model running it is
  the MANAGER, not the implementer. Triggers when the user appends "/plan-loop"
  to a message, or asks to "plan this out" or "prepare and plan these tasks". Outputs go to `.agents/skills/plan-loop/outputs/`. Not tied to
  project-specific tools; bootstraps `.agents/` if missing.
---

# /plan-loop — Task Preparation and Planning Loop

When the user shares a task list, feature request or goal and says `/plan-loop`,
run the stages below in order, write one plain-markdown implementation plan,
and present it in chat for approval. Target time: **25-30 minutes**.

**Provider-agnostic rule.** The skill behaves the same in every agent harness.
Do **not** call `EnterPlanMode` / `ExitPlanMode`, Codex's plan mode, or
Antigravity's plan-approval flow; they are provider-specific and cost extra
tokens and latency for no benefit here. Follow the `implementation_plan.md`
pattern instead: write a plain file, summarise it in chat, and ask "shall I
implement this plan?" with the harness's ask tool (see Harness compatibility).

## Harness compatibility

| Harness | Ask tool | Sub-agents / model ladder |
| --- | --- | --- |
| Claude Code | `AskUserQuestion` (max 4 questions per call) | `Agent` tool with `model`: `haiku` / `sonnet` / `opus` |
| Codex | its ask-question tool (or plain chat question if none) | `sol` / `terra` / `luna` |
| Antigravity / Gemini | its ask tool (or plain chat question) | `flash_lite` / `flash` / `pro` |

If the harness has no ask tool, ask in chat and wait for the reply.

## Global install

Check whether this skill exists in the current harness's global skill dir:
`~/.claude/skills/` (Claude Code), `~/.codex/skills/` (Codex),
`~/.gemini/antigravity/skills/` (Antigravity/Gemini), `~/.agents/skills/`
(generic). If it is missing, copy `.agents/skills/plan-loop/` (SKILL.md and
`references/`, never `outputs/` or `state/`) from the repo into that dir, or
run `python .agents/tools/skill_sync.py --install-global` if the tool supports
it. Mention the install in one line.

## Precedence and LOCAL.md

If the project has its own full `.agents/skills/plan-loop/SKILL.md` defining a
different flow, that project-specific flow is **more specific and wins**.

If `.agents/skills/plan-loop/LOCAL.md` exists, read it too; on conflict LOCAL.md
wins. The canonical `SKILL.md` and `references/` are copied verbatim into every
repo; repo-specific rules (role/plan locations, live-server rules) live only in
`LOCAL.md`.

---

## Budgets (do not exceed)

The longest tour in the skill family, but still bounded: one pass per stage.

| Stage | Limit |
| --- | --- |
| 1. Role docs | At most **5-8 fixes**; the rest go to the plan's "Open Notes". |
| 2. Research | 5 searches, at most 2 sources per search. No deep reading. |
| 3-5. Skill/tool/test | Targeted inventory reads; one pass per layer. |
| 6. Questions + plan | 5 questions in one round (two rounds if the tool takes 4), then one plan file. |
| 7. Delegation | At most **5** sub-agents; model by task type (`references/delegation-model.md`). |
| New files | 15 total (5+5+5); more needs user approval. |

If evidence for a stage does not come quickly, leave it incomplete, add a
"needs verification" note to the plan, and move on.

Sibling ceilings: `/sup` 5-10 min, `/goodbye` 15-20 min, `/plan-loop` 25-30 min.

---

## Choosing the active role

All outputs belong to **one role**. Before Stage 0:

1. If the user named a role ("as product manager"), use it.
2. Otherwise read the `AGENT.md` files under `.agents/roles/`, pick the closest
   to the task, and justify the pick in one sentence.
3. Still unclear: default to `01_product-manager` (else the lowest-numbered
   role; if there is no roles folder, see Stop conditions).

Call it `$ROLE` (e.g. `01_product-manager`). It does not change during a run.

## Output locations

Everything is written under the project's `.agents/` (bootstrapped in Stage 0).
Tool-specific folders such as `.cursor/` or Copilot instructions are unrelated.

| Output | Path |
| --- | --- |
| Research notes | `.agents/skills/plan-loop/outputs/plan-research-YYYY-MM-DD.toon` |
| Implementation plan | `.agents/skills/plan-loop/outputs/plan-implementation-YYYY-MM-DD-<topic>.toon` |
| Created skills | `.agents/skills/<skill-name>/SKILL.md` |
| Created tools | `.agents/tools/<tool_name>.py` |
| Created tests | `.agents/tests/test_<topic>.py` |

Each skill keeps its plans, reports and state in its own folder:
`.agents/skills/<skill>/outputs/` (plans, reports, research) and `state/`
(status). Category folder names are always plural (`outputs/`, never
`output/`), so moving or removing a skill takes its outputs with it.
The legacy central folder `.agents/auto/` (if present) is abandoned: write
nothing new there.

## Folders and naming

Every path this skill produces follows `references/naming-standards.md`; read
it **before** creating a new file or folder. In short: role folder
`NN_kebab-case`, tool `snake_case.py`, test `test_snake_case.py`, skill
`kebab-case/`, dates ISO 8601 (`YYYY-MM-DD`), no spaces, accents or capitals in
file names. Do not rename existing non-conforming files (broken-reference
risk); just note them in the plan.

---

## Stage 0 — `.agents/` bootstrap

```bash
test -d .agents && echo exists || echo missing
```

**Missing:** create `.agents/skills/`, `.agents/tools/`, `.agents/tests/`,
`.agents/skills/plan-loop/outputs/`, plus a short `.agents/README.md`
explaining each folder in one paragraph (skill = `SKILL.md` with
`name`/`description` frontmatter; tool = Python + `argparse --json` + mandatory
`status` field; test = pytest + `@pytest.mark.static`/`live`;
`skills/<skill>/outputs/` = that skill's plans, reports and research). Never
rewrite this README later; projects may extend it.

**Present:** touch nothing except creating `.agents/skills/plan-loop/outputs/`
if absent. Go to Stage 1.

---

## Stage 1 — Improve the role docs

**At the start of every run**, read and improve everything under
`.agents/roles/$ROLE/`. This stage is never skipped: later stages take their
context from it.

Typical files (read if present; do not invent files, create only what is
genuinely missing and needed):

| File | Check |
| --- | --- |
| `AGENT.md` | Role definition, limits and decision authority are current |
| `KNOWLEDGE.toon` | Accumulated domain/technical knowledge is still true |
| `MEMORY.toon` | Decision log (append-only); write any new decision |
| `TASKS.toon` | Open/closed items reflect reality |
| `PLAN.toon` (optional) | Current plan still valid; stale or finished sections move to `PLAN-archive.toon` in the same folder (if the repo uses it) |

For each file check three things:

1. **Factual accuracy** — any claim contradicting code, git history or live
   state? Fix it.
2. **Stale references** — deleted/renamed files, removed tools, roles that no
   longer exist? Update.
3. **Missing records** — a decision, task or fact from this run that should be
   written? Add it (decision to `MEMORY.toon`, task to `TASKS.toon`, lasting
   knowledge to `KNOWLEDGE.toon`).

Constraints:

- Unsure whether a claim is true: **do not change it**; add a "needs
  verification" note to the plan.
- Never rewrite dated history (old `MEMORY.toon` entries, archived plans).
- This is not an audit: at most **5-8 concrete fixes**, then move on.

Output format:

```markdown
| File | Change | Reason |
|------|--------|--------|
| AGENT.md | [what changed / "untouched"] | [why] |
```

---

## Stage 2 — Web research (5 searches)

Analyse `$TASK` and run **exactly 5** web searches, one per angle: topic,
competitors/alternatives, solution/implementation, pitfalls/failures,
validation/measurement. Read `references/research-playbook.md` before
searching (query patterns, source-quality ladder, recording format).

Write results to `.agents/skills/plan-loop/outputs/plan-research-YYYY-MM-DD.toon`
(append-only; a second run the same day adds a sub-heading, not a new file).

Constraints: no writes to project files during research; never record secrets,
API keys or credentials (report the risk only); summarise in your own words,
never copy.

---

## Stages 3-5 — Skill / tool / test selection (5 slots each)

From `$TASK` and the Stage 2 findings choose **5 skills**, **5 python tools**
and **5 tests**; each layer builds on the previous one.

Decision tree per slot: **existing is enough?** pick it and say why ·
**exists but incomplete?** propose an update (do not apply it now; note it in
the plan) · **nothing exists?** create it.

Inventory first: `.agents/skills/*/SKILL.md` frontmatter,
`.agents/tools/*.py` docstrings, `.agents/tests/test_*.py`. The project's
inventory is the single source; never add a local skill that duplicates a
global one.

**Five slots is not a quota.** If fewer things are genuinely relevant, fill
fewer and say why. Unevidenced creation is forbidden.

Before **creating** anything, read `references/creation-rules.md` (frontmatter,
argparse `--json`, mandatory `status` field, pytest markers, paths). Not needed
for selection only.

Output per layer:

```markdown
| # | Name | Status | Reason |
|---|------|--------|--------|
| 1-5 | ... | Existing / Update / New | ... |
```

---

## Stage 6 — 5 questions + implementation plan

### Questions

Weigh everything so far and ask the user **exactly 5** clarifying questions:

1. **Scope** — an ambiguity that would narrow or widen the task.
2. **Design decision** — preference where several valid approaches exist.
3. **Priority / dependency** — ordering, timing, relation to other work.
4. **Risk / rollback** — what is an acceptable outcome if it goes wrong; rollback strategy.
5. **Definition of done** — which concrete evidence makes this "finished".

Use the ask tool (two rounds if it takes at most 4 questions per call; never
cut questions). Wait for the answers.

### Write the plan file

After the answers, write
`.agents/skills/plan-loop/outputs/plan-implementation-YYYY-MM-DD-<topic>.toon`
(same spirit as Antigravity's `implementation_plan.md`: a plain file, no special
tool mode). Read `references/plan-template.md` for the full section list
(Role, Role Doc Updates, Research Summary, Prepared Tooling, User Decisions,
Proposed Changes, Delegation, Verification Plan with a live smoke test for any
external path, Rollback, Open Notes) and a worked example. A monkeypatched test
only proves chain logic; an empty live-smoke line means the work is not "done".

### Ask for approval

Show a short summary in chat and ask for approval with the ask tool ("Approve
and implement" / "Request changes" / "Cancel"). Do not start implementing
before approval. Never call `EnterPlanMode` / `ExitPlanMode`; this step runs
purely on the skill's own file + question mechanism.

---

## Stage 7 — Implementation delegation (at most 5 sub-agents)

**The model running this skill is the manager, not the implementer.** The job
reduces to: split the work into independent parts, give each part to the
**cheapest model that can do it**, and verify every result **with a command you
run yourself**. Full contract: `references/delegation-model.md`.

| Task type | Claude Code | Codex | Antigravity/Gemini | Effort |
| --- | --- | --- | --- | --- |
| Mechanical (moves, renames, counts) | `haiku` | `sol` | `flash_lite` | low |
| Search / inventory / **visual review** | `haiku`-`sonnet` | `sol`-`terra` | `flash` | low-medium |
| Multi-step, judgement needed | `sonnet` | `terra` | `pro` | medium-high |
| Architecture / design decision | `opus` | `luna` | `pro` | high |

There is no fixed default model: pick the cheapest adequate level for each
sub-agent; never inherit the environment default. Delegate visual
interpretation and ask for a **text report**; keep the image itself out of the
manager's context.

**Do not delegate** when the work fits one file and one pass, or when the
brief would be longer than the job: do it directly.

**Scope separation is mandatory.** Parallel agents get disjoint file/directory
scopes, and every prompt carries a "DO NOT touch these paths; another agent is
running in parallel" block.

**Verification stays with the coordinator.** A sub-agent's "done" is not
evidence: read the changed files, run the relevant test/lint command, confirm
the plan's done criterion. Unverifiable output is not "done".

---

## Stage 8 — Closing

**5 new task suggestions (mandatory).** After the user's tasks are finished,
however many there were, suggest **exactly 5 new tasks**. They come from repo
state, open `TASKS.toon` items, failing tests and findings from this run; show
evidence for each, invent none. Do not suggest work the user rejected or said
not to mention. Suggestions are only suggestions: do not implement them or
write them to `TASKS.toon` until the user picks.

**Commit.** When all tasks are done, commit in every affected repo **without
asking**. Never `git add -A`: another session's staged files would leak into
your commit; stage your own files by name. After committing, confirm with
`git log -1 --oneline` (do not trust command output alone; git maintenance
errors such as `fatal: renaming pack` look like failures but do not break the
commit). If a remote exists, ask **only before push**, one line.

**Closing summary** in chat:

```
## Completed
[what was done / which command verified it]

## Blocked
[what / why / who can unblock]

## Next 5 suggestions
[what / evidence / why]
```

---

## Order and rationale

1. **Bootstrap first** — without `.agents/` nothing has a place to write.
2. **Role docs next** — later context comes from the role; research on stale context is stale.
3. **Research third** — skill/tool choice without outside knowledge is blind.
4. **Skill -> Tool -> Test** — each layer rests on the previous one.
5. **Questions near the end** — the best questions need all the context.
6. **Plan file last** — with all inputs ready the plan is concrete; a plain
   file + ask-tool approval replaces any heavy plan mode.
7. **Delegation after approval** — the work definition comes only from an
   approved plan; max 5 sub-agents, model by task type, verification by the
   coordinator.

## Stop conditions

- Task unclear or too broad: go back to the user and ask to narrow it.
- No role can be chosen and `.agents/roles/` is empty: ask; do not invent a role folder.
- Research surfaces a secret, credential or personal data: do not record it; report the risk.
- Conflict with an existing skill/tool/test: do not overwrite; propose an update.
- New file count would exceed 15 (5+5+5): get user approval.
- Stage 1 needs more than 8 fixes: do the first 5-8, list the rest in "Open Notes".
- The project defines its own `/plan-loop`-like flow: prioritise it; do not rerun this one.
- A sub-agent's output cannot be verified or misses the done criterion: do not
  call it done; tell the user; never silently move on.
- Commit rules: never `git add -A`, `--no-verify`, force push or `reset --hard`; ask only before push.

**Never write to a local `.claude/`.** Skill, plan, report and log outputs go
only under `.agents/`; `.claude/` is Claude Code's own configuration. Global
skills live in the harness's global dir (e.g. `~/.claude/skills/`); no other
local `.claude/skills/` is opened.

## Templates

Fill-in files in `templates/`.

| File | Use when |
| --- | --- |
| `templates/implementation-plan.toon` | Stage 6: skeleton of the single plan file (filled by `plan_scaffold.py`). |
| `templates/research-notes.toon` | Stage 2: record the 5 searches with source, finding and impact. |
| `templates/question-set.toon` | Stage 6: the 5 clarifying questions with recommended defaults. |
| `templates/subagent-brief.toon` | Stage 7: brief for each delegated agent (scope, forbidden paths, done criterion). |
| `templates/closing-summary.toon` | Stage 8: Completed / Blocked / Next 5 suggestions plus commits. |

## Scripts

Stdlib Python in `scripts/`. Each supports `--json` (with a `status` field) and `--selftest`; they are read-only unless `--write` is passed.

| Script | Use when |
| --- | --- |
| `scripts/plan_scaffold.py` | Stage 6: create `plan-implementation-<date>-<slug>.toon` from the template (`--write`). |
| `scripts/research_log.py` | Stage 2: append numbered findings and check there are exactly 5 (`--add --write`). |
| `scripts/brief_builder.py` | Stage 7: render a sub-agent brief from goal, scope, forbidden paths and verify command. |
| `scripts/subagent_scope_check.py` | Stage 7: after an agent finishes, fail if it changed files outside its scope. |
| `scripts/plan_lint.py` | Before asking for approval: required sections, row counts, placeholders, secrets. |

## Structured outputs

Use TOON for reusable records and reports. Fill the matching template with verified values. Keep native formats for executable configs, web pages, media, public copy and protocol files. Read older Markdown reports when resuming. Preserve local overrides.

- Templates: `templates/closing-summary.toon`, `templates/implementation-plan.toon`, `templates/question-set.toon`, `templates/research-notes.toon`, `templates/subagent-brief.toon`
- References: `references/creation-rules.md`, `references/delegation-model.md`, `references/naming-standards.md`, `references/plan-template.md`, `references/research-playbook.md`
\nTOON helpers use the shared codec in the sibling welcome skill. Install both together.\n