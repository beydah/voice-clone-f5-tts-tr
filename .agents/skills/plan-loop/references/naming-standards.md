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
