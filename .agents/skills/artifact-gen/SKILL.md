---
name: artifact-gen
description: Generates, verifies and republishes single-file HTML artifacts (interactive dashboards, weekly management reports, slide-style pages, one-page explainers) from the repository's own source of truth - database schema, row counts, file inventories and git history - through a repo build script, never by hand-editing the generated HTML. Use for "artifact-gen", "artifact-build" (old name), "build an artifact", "rebuild the artifact", "regenerate the dashboard", "update the weekly report page", "republish the artifact", "make a one-page HTML report". Not for standalone diagrams or charts (diagram-gen), still images (image-gen) or redesigning an existing app UI (ui-optimization). Canonical version; a project-level LOCAL.md supplies the build command, design tokens and output paths.
version: 3
---

# /artifact-gen - Generate and Verify Single-File HTML Artifacts

Generated single-file HTML pages (dashboards, weekly reports, slide pages, explainers) are products
of a build script. Facts (schema, counts, inventory, git history) are read from the repo at build
time; only narrative text is written by hand, inside the build script. Generated files are never
edited by hand: change the source or the script, then rebuild. Formerly `artifact-build`.

## Step 0 - Local override (every run)

Read `LOCAL.md` next to this file (or `.agents/skills/artifact-gen/LOCAL.md` in the working repo).
It defines the build command, entry script, output file names, design tokens and publish target.
If it is missing, locate the build entry point (`tools/**/build*.py`, `scripts/build*`,
`package.json` scripts) and confirm with the user before running anything that writes outside
`outputs/`. Repo-specific facts never go in this canonical file.

## Step 1 - Intake: 5 questions

Ask the user all five in one message, each with a recommended default so the user can answer "defaults" or
change one line. When no one can answer (sub-agent, scheduled run), proceed with the defaults and list
them as **Assumptions** in the report. Skip a question only when the brief already answers it.

| # | Question | Recommended default |
|---|---|---|
| 1 | **Purpose and audience** - who reads it and what should they decide or notice? | Internal team status page; lead with the 3 numbers that changed |
| 2 | **Format and size** - dashboard, weekly report, slide-style page or explainer; target widths? | Single scrolling page, readable at 360 / 768 / 1280 px, < 500 KB |
| 3 | **Content and source** - which facts, from which source (DB, CSV/JSON, git, file inventory)? | Sources named in `LOCAL.md`; no number without a source |
| 4 | **Style and brand** - project design tokens or the shell defaults; light or dark? | `LOCAL.md` tokens, else `templates/artifact-shell.html` light theme |
| 5 | **Delivery and constraints** - local only or also published; republish an existing URL? | Save to `outputs/<topic>_YYMMDD.html`; publish only when asked, as a new version of the same artifact |

## Workflow

1. **Resolve the build** from `LOCAL.md` (command, working directory, inputs, outputs; config keys
   in `references/build-pipeline.toon` `build_config`). New project: copy the shell
   (`templates/artifact-shell.html`, or `templates/paged-artifact.html` for slide-style pages) and the
   section templates you need into the repo's build folder.
2. **Check inputs** are current (`references/data-sources.toon`):
   `python scripts/data_snapshot.py --sqlite <db> --table <t> --json` captures counts. Stop and
   report when a source is missing rather than inventing numbers.
3. **Run the build** exactly as documented; deterministic and idempotent. To inline local
   CSS/JS/images: `python scripts/build_artifact.py --entry <in.html> --out <out.html> --write`.
   Paged pages: `--paged-build <pages_dir>` then `--paged-check <file>`.
4. **Verify** with `references/verification-checklist.toon` (checks V1-V19, rubric):
   `html_size_budget.py`, `link_check.py`, `artifact_diff.py` against the previous build, then render
   at 360 / 768 / 1280 px (a cheap sub-agent can do the visual pass if the environment offers one).
   Write the build record to `outputs/<topic>_build-record_YYMMDD.toon` using the `build_record`
   fields in that reference.
5. **Publish only when asked** (`references/publishing.toon`): save the full HTML locally in the same
   step, republish as a new version of the same artifact, never delete old versions.
6. **Report**: files written, facts checked, publish link (if any), assumptions and risks.

## Templates

| Template | Use when |
|---|---|
| `templates/artifact-shell.html` | Scrolling page: dashboard, weekly report, explainer page |
| `templates/paged-artifact.html` | Slide-style page; filled by `build_artifact.py --paged-build` |
| `templates/dashboard-section.html` | Metric cards plus a table |
| `templates/report-section.html` | Narrative status: what changed, why, next, risks |
| `templates/explainer-section.html` | One concept: answer, explanation, SVG figure, table alternative |

## Quality bar

Score truth, self-contained, readability, accessibility, safety/reproducibility 0-20 each
(definitions in `references/verification-checklist.toon`); ship at >= 80/100 with no zero.

## Rules

- Never edit generated outputs by hand; change inputs or the build script and rebuild.
- Each build owns only its declared outputs.
- Narrative lives in the build script; facts come from the repo. Redact connection strings and personal data.
- Follow the project's design language (repo `AGENTS.md` or `LOCAL.md`); page rules in `references/single-file-html.toon`.
- Publishing to external systems is a separate, user-approved step.

## Files

- `references/` (TOON): `build-pipeline`, `single-file-html`, `data-sources`, `verification-checklist`, `publishing`.
- `scripts/` (stdlib Python, `--json` with `status` ok/warn/fail, `--selftest`, read-only unless `--write`):
  `build_artifact.py` (inline assets, paged build/check), `html_size_budget.py`, `link_check.py`,
  `data_snapshot.py`, `artifact_diff.py`. Tests in `tests/` (`python -m pytest skills/artifact-gen/tests -q`).
- `outputs/`: pages (`<topic>_YYMMDD.html`), build records and publish records (`.toon`).
