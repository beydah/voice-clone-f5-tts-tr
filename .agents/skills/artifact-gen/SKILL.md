---
name: artifact-gen
description: Generates, verifies and republishes single-file HTML artifacts (interactive dashboards, weekly management reports, slide-style pages, one-page explainers) from the repository's own source of truth - database schema, row counts, file inventories and git history - through a repo build script, never by hand-editing the generated HTML. Use for "artifact-gen", "artifact-build" (old name), "build an artifact", "rebuild the artifact", "regenerate the dashboard", "update the weekly report page", "republish the artifact", "make a one-page HTML report". Canonical version; a project-level LOCAL.md supplies the build command, design tokens and output paths.
version: 3
---

# /artifact-gen - Generate and Verify Single-File HTML Artifacts

Generated single-file HTML pages (dashboards, weekly reports, slide pages, explainers) are products
of a build script. Facts (schema, counts, inventory, git history) are read from the repo at build
time; only narrative text is written by hand, inside the build script. Generated files are never
edited by hand: change the source or the script, then rebuild. Formerly `artifact-build`.

## Step 0 - Local override (every run)

Read `LOCAL.md` next to this file (or `.agents/skills/artifact-gen/LOCAL.md` in the working repo).
It defines the **build command, entry script, output file names, design tokens and publish target**.
If it is missing, locate the build entry point (`tools/**/build*.py`, `scripts/build*`,
`package.json` scripts) and confirm with the user before running anything that writes outside
`outputs/`. Repo-specific facts never go in this canonical file.

## Step 1 - Intake: 5 questions

Ask all five in one message, each with a recommended default so the user can answer "defaults" or
change one line. With no user channel (sub-agent, scheduled run), proceed with the defaults and list
them as **Assumptions** in the report. Skip a question only when the brief already answers it.

| # | Question | Recommended default |
|---|---|---|
| 1 | **Purpose and audience** - who reads it and what should they decide or notice? | Internal team status page; lead with the 3 numbers that changed |
| 2 | **Format and size** - dashboard, weekly report, slide-style page or explainer; target widths? | Single scrolling page, readable at 360 / 768 / 1280 px, < 500 KB |
| 3 | **Content and source** - which facts, from which source (DB, CSV/JSON, git, file inventory)? | Sources named in `LOCAL.md`; no number without a source |
| 4 | **Style and brand** - project design tokens or the shell defaults; light or dark? | `LOCAL.md` tokens, else `templates/artifact-shell.html` light theme |
| 5 | **Delivery and constraints** - local only or also published; republish an existing URL? | Save to `outputs/<topic>_YYMMDD.html`; publish only when asked, as a new version of the same artifact |

## Workflow

1. **Resolve the build** from `LOCAL.md` (command, working directory, inputs, outputs). New project:
   copy `templates/build-config.json`, `templates/artifact-shell.html` and
   `templates/dashboard-section.html` into the repo's build folder and fill them.
2. **Check inputs** are current: database reachable, git history available, inventory folders
   present. `python scripts/data_snapshot.py <source> --json` captures counts. Fail loudly when a
   source is missing; never fabricate numbers.
3. **Run the build** exactly as documented. It must be deterministic and idempotent. To inline
   local CSS/JS/images into one file: `python scripts/build_artifact.py --entry <in.html> --out <out.html> --write`.
4. **Verify** (see Quality bar): `html_size_budget.py`, `link_check.py`, `artifact_diff.py` against
   the previous build, then render at desktop and mobile widths (browser pane or Playwright
   screenshot; a small-tier sub-agent can do the visual pass) and fill `templates/build-record.toon`.
5. **Save locally in the same step as any publish.** The full HTML stays in `outputs/` (or the
   `LOCAL.md` path). Republish to the existing artifact as a new version; never delete old versions.
6. **Changelog and report**: fill the `changelog` block of `templates/build-record.toon`; report files written, facts
   checked, publish link (if any), assumptions and risks.

## Quality bar (judge rubric)

Score each line 0-20; ship at >= 80/100 with no zero. Below that, fix and rebuild.

| Dimension | 20 means |
|---|---|
| **Truth** | >= 3 facts re-derived independently from the source match; totals add up; "as of" date correct |
| **Self-contained** | One HTML file, inline CSS/JS, works from `file://`, no failed requests, within size budget |
| **Readability** | Clear hierarchy, key numbers first, no overflow at 360 / 768 / 1280 px, no placeholder text |
| **Accessibility** | One `h1`, ordered headings, contrast >= 4.5:1, keyboard focus, text alternative for charts |
| **Safety and reproducibility** | No secrets, tokens, personal data or local paths; rebuild gives an identical hash |

## Rules

- Never edit generated outputs by hand; change inputs or the build script and rebuild.
- Each build owns only its declared outputs; do not touch other artifacts' files.
- Narrative lives in the build script, facts come from the repo. Redact connection strings and personal data.
- Follow the project's design language (repo `AGENTS.md` or `LOCAL.md`).
- Publishing to external systems is a separate, user-approved step.

## Harness and install

| Harness | Skill location | Notes |
|---|---|---|
| Claude Code | `.agents/skills/artifact-gen/` or `~/.claude/skills/artifact-gen/` | Publishing uses the artifact tools when available |
| Codex | `~/.codex/skills/artifact-gen/` or repo `.agents/skills/` | Save HTML locally; publish only if asked; ask intake as one numbered message |
| Antigravity / Gemini | repo `.agents/skills/` or `~/.gemini/antigravity/skills/artifact-gen/` | Same local-first rule |

Sub-agent tiers: small = haiku / sol / flash_lite, medium = sonnet / terra / flash, large = opus / luna / pro.
Global install: copy this folder (without `outputs/`, `state/`) into the harness skill folder, or run
`python .agents/tools/skill_sync.py --install-global` when that tool exists.

## File map

| Path | Use |
|---|---|
| [references/build-pipeline.md](references/build-pipeline.md) | Stages from source of truth to publish, determinism, failure causes |
| [references/single-file-html.md](references/single-file-html.md) | Template/render rules: size, offline, a11y structure |
| [references/data-sources.md](references/data-sources.md) | Schema, row counts, inventories, git history commands |
| [references/verification-checklist.md](references/verification-checklist.md) | Full post-build checklist, before publishing |
| [references/publishing.md](references/publishing.md) | Publishing, republishing as a new version, local copy |
| [templates/artifact-shell.html](templates/artifact-shell.html) | Light-theme single-file page shell (inline CSS/JS) |
| [templates/paged-artifact.html](templates/paged-artifact.html) | Paged single-file artifact shell (one slide section per page, pips, prev/next, keyboard, `#sN`); filled by `build_artifact.py --paged-build` |
| [templates/dashboard-section.html](templates/dashboard-section.html) | Metric cards and table section for the shell |
| [templates/build-config.json](templates/build-config.json) | Build inputs, sources, size budget, verify settings |
| [templates/build-record.toon](templates/build-record.toon) | Per-build verification record with fact spot-checks plus the changelog entry |
| [scripts/build_artifact.py](scripts/build_artifact.py) | Inline local CSS, JS and images into one HTML file (`--write`); `--paged-build DIR` / `--paged-check FILE` build and verify a paged artifact from page fragments |
| [scripts/html_size_budget.py](scripts/html_size_budget.py) | Size breakdown and external-request budget |
| [scripts/link_check.py](scripts/link_check.py) | Anchors, ids, local refs (`--probe-external` for network) |
| [scripts/data_snapshot.py](scripts/data_snapshot.py) | Row counts from SQLite (read-only), CSV and JSON |
| [scripts/artifact_diff.py](scripts/artifact_diff.py) | Compare two builds: size, ids, numbers, text |

All scripts: stdlib Python, `--json` with `status` ok/warn/fail, `--selftest`, read-only unless `--write`.
Outputs go to `outputs/` (git-ignored); resumable state to `state/`.

## Structured outputs

Use TOON for reusable records and reports. Fill the matching template with verified values. Keep native formats for executable configs, web pages, media, public copy and protocol files. Read older Markdown reports when resuming. Preserve local overrides.

- Templates: `templates/artifact-shell.html`, `templates/build-config.json`, `templates/build-record.toon`, `templates/dashboard-section.html`, `templates/paged-artifact.html`
- References: `references/build-pipeline.md`, `references/data-sources.md`, `references/publishing.md`, `references/single-file-html.md`, `references/verification-checklist.md`
