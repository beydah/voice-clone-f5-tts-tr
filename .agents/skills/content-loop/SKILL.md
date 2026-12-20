---
name: content-loop
description: >
  Brings one or more CMS content items (pages, posts, custom post types, tracker records) to
  publish-ready quality through a writer-judge loop scored on SEO, GEO, AEO, FISHING (hook/CTR)
  and TRUST, each dimension >= 80, then hands the result to human review. Carries the content
  quality rules (source fidelity, keyword model, headings, FAQ, internal links, leaks, schema).
  Use when the user says "content-loop", "write/revise this content", "update according to the
  revision notes", "run these ids through content-loop", or asks to write, revise or judge site
  copy. Not for auditing a whole site's search visibility (use search-audit) or for live page
  edits in WordPress/Elementor (use wp-live-change). A repo's LOCAL.md overrides this file.
version: 5
---

# content-loop: writer-judge content loop

Generic method for any CMS content site. Product facts (site names, endpoints, commands,
statuses, keyword lists, brand tone, local thresholds) live only in the repo's `LOCAL.md`.

| Read | When |
|---|---|
| `references/flow.toon` | Always: roles, done criterion, steps, agent budget, verification, lessons |
| `references/quality-rules.toon` | Always: shared writer brief = judge check, target table, title patterns |
| `references/judge-rubric.toon` | Briefing or running the judge, interpreting scores, 14-item checklist |
| `references/brief-guide.toon` | New item or major revision: key1-key5, SERP note, search-console data, sources |
| `references/revision-playbook.toon` | Editor notes, revising a published item, no-regression proof, +14/+28 days |

## Setup (every run)

1. If `.agents/skills/content-loop/LOCAL.md` exists, read it first. Its rules, commands,
   thresholds, statuses and paths win over this file; files it points to are part of it.
2. No `LOCAL.md` but `.agents/` exists: create it from the product slots below, filled from
   `AGENTS.md`, `.agents/tools/`, `.agents/flows/` and `.agents/roles/*/RULES.toon`. Write
   `TODO (verify)` for anything unconfirmed; don't invent. Tell the user in one line.
3. No `.agents/`: don't scaffold; run generically and ask the user for the missing facts.
4. Global install if missing: `python .agents/tools/skill_sync.py --install-global --json`, else
   copy `SKILL.md`, `references/`, `templates/`, `scripts/` (not `LOCAL.md` or `outputs/`).

## Loop (full steps in `references/flow.toon`)

1. Prepare: fetch the item, its raw source and open editor notes; read 2-3 sibling items of the
   same type. Fill `templates/content-brief.toon` (`scripts/brief_builder.py` prefills it).
2. Plan keywords: key1-key4 content-specific and buyer-intent; key5 exactly one from the approved
   list; no clash with other pages.
3. Write: a writer sub-agent gets `templates/writer-prompt.toon`, the brief, the source and the
   target table verbatim; it writes only its own draft.
4. Auto score: the product score tool returns no errors and KPI >= 80%. Local helpers:
   `keyword_density.py`, `readability_score.py`, `leak_check.py`.
5. Judge: a separate sub-agent on a different model tier gets draft + source + rubric only,
   builds the claim -> source table and answers in the `templates/judge-report.toon` shape.
   All five of SEO / GEO / AEO / FISHING / TRUST >= 80, or a concrete revision list.
6. Revise (default max 3 rounds, stop on stagnation; `revision_diff.py` proves scope), record
   it in `templates/revision-note.toon`, pass `templates/publish-checklist.toon`, then deliver
   to the human-review status. Failed items are reported, not delivered.

If the environment has no sub-agents, run writer and judge as separate sequential passes with
fresh context; never judge your own draft in the same pass. Use the strongest available model
for writing and a different, cheaper capable tier for judging unless `LOCAL.md` pins models.

## Principles

- The coordinator manages, it doesn't write: it splits work, briefs agents and verifies every
  output with a command it runs itself. An agent's "done" is not evidence.
- Agent budget 5-10 per batch; parallel agents get disjoint file scopes.
- The user's editor note beats a rule; apply it and report the conflict.
- A new editor lesson becomes a principle first (in `LOCAL.md` or the role `RULES.toon`); add a
  hard tool gate only where breaking it causes real harm. Too many rules make robotic text.
- Publishing is a human action. Writing to a CMS, tracker or other external system, and any git
  push, needs the user's explicit approval first, because those changes are public.

## Product slots (filled in LOCAL.md)

- Content source (CMS type / REST base / tracker path) and raw-source location
- Commands: fetch, notes, score, judge helper, deliver/push, read-back
- Delivery status and lifecycle; who may write which status
- Draft and backup folders
- Approved and negative keyword lists
- Title patterns per content type; type-specific structural exceptions
- Brand name, tone (form of address), contact URL, forbidden brand names
- JSON-LD nodes the theme already prints
- Local thresholds that differ from the shared target table
- Revision round limit, writer/judge models, credential location (never printed)

## Scripts and outputs

Scripts are stdlib, `--json` with `status` ok/warn/fail, `--selftest`, read-only unless
`--write`; each has a test in `tests/` (`python -m pytest skills/content-loop/tests -q`).

| Script | Use |
|---|---|
| `scripts/brief_builder.py` | Fill the brief from title, keywords, sources (`--write` saves TOON) |
| `scripts/keyword_density.py` | Keyword count, density, first-100-words presence |
| `scripts/readability_score.py` | Flesch score, sentence and paragraph length |
| `scripts/leak_check.py` | Placeholders, TODOs, prompt text, local hosts, secret-like strings |
| `scripts/revision_diff.py` | Compare two versions: similarity, headings and links lost or added |

Copy templates into `outputs/` and fill them there; never edit templates in place. Records
(briefs, judge reports, revision notes, checklists, round tables) are `.toon`; a run report
for humans is `.md`. Public copy keeps the CMS's native format. TOON helpers use the shared
codec in the sibling welcome skill, so install both together.
