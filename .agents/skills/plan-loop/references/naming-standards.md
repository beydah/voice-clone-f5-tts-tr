# Folder, File and Naming Standards

Every path `plan-loop` produces follows these rules. Sibling skills also refer
here when they create new files.

If an existing file breaks these rules, **do not rename it** (broken-reference
risk); only add a note to the implementation plan.

| Entity | Rule | Example |
| --- | --- | --- |
| Role folder | `NN_kebab-case` (two-digit order + hyphen) | `02_automation-engineer` |
| Plan / research folder | `outputs/` under the skill itself (`state/` for status) | `.agents/skills/plan-loop/outputs/` |
| Research file | `plan-research-YYYY-MM-DD.toon` | `plan-research-2026-09-04.md` |
| Plan file | `plan-implementation-YYYY-MM-DD-<topic>.toon` | `plan-implementation-2026-09-04-ssr-parity.md` |
| Skill folder | `kebab-case/SKILL.md` | `.agents/skills/ssr-data-parity/SKILL.md` |
| Tool file | `snake_case.py` | `.agents/tools/render_parity_audit.py` |
| Test file | `test_snake_case.py` | `.agents/tests/test_render_parity.py` |

General rules:

- No spaces, accented characters or capitals in file names; only `a-z`, `0-9`,
  `-` and `_`.
- Dates are **ISO 8601** (`YYYY-MM-DD`) everywhere in these file names; never
  a local format.
- `<topic>` is at most 5 words, kebab-case, and identifies the task.
- A second research run the same day does **not** open a new file; append a
  sub-heading to the existing `plan-research-YYYY-MM-DD.toon`.
- A second plan the same day has a different `<topic>`, so it is a separate
  file; that is normal.
- Verify a directory exists before adding a file; create it if not.

## Output locations

Everything is written under the project's `.agents/`; tool-specific folders such as `.cursor/`
or Copilot instructions are unrelated. Never write skill output to a local `.claude/` (that is
Claude Code's own configuration).

| Output | Path |
| --- | --- |
| Research notes | `.agents/skills/plan-loop/outputs/plan-research-YYYY-MM-DD.toon` |
| Implementation plan | `.agents/skills/plan-loop/outputs/plan-implementation-YYYY-MM-DD-<topic>.toon` |
| Created skills | `.agents/skills/<skill-name>/SKILL.md` |
| Created tools | `.agents/tools/<tool_name>.py` |
| Created tests | `.agents/tests/test_<topic>.py` |

Each skill keeps plans, reports and research in its own `outputs/` and status in `state/`
(always plural), so moving a skill takes its outputs with it. The legacy central folder
`.agents/auto/` is abandoned: write nothing new there.

## Stage 0 — `.agents/` bootstrap

`test -d .agents && echo exists || echo missing`

- Missing: create `.agents/skills/`, `.agents/tools/`, `.agents/tests/`,
  `.agents/skills/plan-loop/outputs/` and a short `.agents/README.md` explaining each folder in
  one paragraph (skill = `SKILL.md` with `name`/`description` frontmatter; tool = Python +
  `argparse --json` + `status` field; test = pytest + `static`/`live` markers;
  `skills/<skill>/outputs/` = that skill's results). Never rewrite this README later.
- Present: only create `.agents/skills/plan-loop/outputs/` if absent.

## Stage 1 — Role doc checklist

Read everything under `.agents/roles/$ROLE/` at the start of every run (never skipped). Do not
invent files; create one only when it is genuinely missing and needed.

| File | Check |
| --- | --- |
| `AGENT.md` | Role definition, limits and decision authority are current |
| `KNOWLEDGE.toon` | Accumulated domain/technical knowledge is still true |
| `MEMORY.toon` | Decision log (append-only); write any new decision |
| `TASKS.toon` | Open/closed items reflect reality |
| `PLAN.toon` (optional) | Still valid; stale or finished sections move to `PLAN-archive.toon` |

Per file check: factual accuracy (claims vs code, git, live state), stale references
(renamed/deleted files, removed tools or roles), missing records from this run. Unsure whether
a claim is true: leave it and add a "needs verification" note to the plan. Never rewrite dated
history. Output a `File | Change | Reason` table.

Role choice: the role the user named; otherwise the `AGENT.md` closest to the task (justify in
one sentence); otherwise `01_product-manager` or the lowest-numbered role. If there is no roles
folder, ask instead of inventing one.
