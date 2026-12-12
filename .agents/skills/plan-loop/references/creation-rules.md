# Skill / Tool / Test Selection and Creation Rules

Full contract for `plan-loop` Stages 3-5. Read this before creating a **new**
skill, tool or test.

---

## Stage 3 — Skills (5 slots)

From `$TASK` and Stage 2 findings, decide **exactly 5** skill slots (fewer if
fewer are genuinely relevant; say why).

### Inventory first

Read the `name` and `description` frontmatter of `.agents/skills/*/SKILL.md`
and list the relevant ones. The project's `.agents/skills/` is the single
source; never open a second local skill that does the same job as a global one.

### Decision tree

1. **Existing skill is enough?** Pick it and explain why.
2. **Exists but incomplete?** Propose an update (do not edit it in this stage;
   add the note to the implementation plan).
3. **None exists?** Create a new skill.

**Five slots is not a quota.** Picking an existing skill counts as a slot.
Never invent an irrelevant skill to reach five.

### Rules for a new skill

- Path: `.agents/skills/<kebab-case-name>/SKILL.md`.
- YAML frontmatter with `name` and `description` is mandatory.
- `description`: concise, trigger-oriented (what it does + when it fires).
- Body: concrete rules, code examples and done criteria.
- Do not duplicate an existing skill; cover a distinct responsibility.

### Output format

```markdown
| # | Skill | Status | Reason |
|---|-------|--------|--------|
| 1-5 | [name] | Existing / Update / New | [why this skill] |
```

---

## Stage 4 — Tools (5 slots)

Decide **exactly 5** Python tools (same "not a quota" rule).

### Inventory first

List `.agents/tools/*.py`; read each one's top docstring or argparse
description.

### Decision tree

Same as Stage 3: pick existing, update, or create.

### Rules for a new tool

- Path: `.agents/tools/<snake_case_name>.py`.
- Python 3.11+ compatible.
- `argparse` with a mandatory `--json` flag.
- JSON output has a mandatory `status` field (`pass` / `fail` / `needs_review`).
- Results go to `stdout`; `stderr` only for errors.
- No external dependencies: standard library + project file system only.
- One-line docstring at the top saying what the tool does.
- Read-only by default.

### Output format

```markdown
| # | Tool | Status | Function |
|---|------|--------|----------|
| 1-5 | [name] | Existing / Update / New | [one sentence] |
```

---

## Stage 5 — Tests (5 slots)

Decide **exactly 5** Python test files (same "not a quota" rule).

### Inventory first

List `.agents/tests/test_*.py`.

### Decision tree

Same as Stage 3: pick existing, update, or create.

### Rules for a new test

- Path: `.agents/tests/test_<topic>.py`.
- Python 3.11+ compatible.
- A pytest marker is mandatory: `@pytest.mark.static` (file-system scan) or
  `@pytest.mark.live` (needs a running server).
- Every test function starts with `test_` and has a descriptive name.
- `assert` statements carry explanatory messages.
- Only `pytest` as an external dependency; the rest is standard library.
- A test checks one verifiable, deterministic condition. No generic
  "does it exist" tests.

### Output format

```markdown
| # | Test | Status | What it verifies |
|---|------|--------|------------------|
| 1-5 | [name] | Existing / Update / New | [one sentence] |
```
