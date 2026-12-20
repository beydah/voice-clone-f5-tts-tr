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
version: 4
---

# content-loop: writer-judge content loop

Generic method for any CMS content site. Product facts (site names, endpoints, commands,
statuses, keyword lists, brand tone, local thresholds) live only in the repo's `LOCAL.md`.

| Read | When |
|---|---|
| `references/flow.md` | Always: roles, threshold, steps, agent budget, verification |
| `references/quality-rules.md` | Always: shared writer brief, judge checklist, target table |
| `references/brief-template.md` | New item or major revision: key1-key5, SERP note, search-console data, sources |
| `references/judge-rubric.md` | Briefing or running the judge, interpreting scores |
| `references/revision-playbook.md` | Editor notes, revising a published item, no-regression proof, +14/+28 day measurement |

## Setup (every run)

1. If `.agents/skills/content-loop/LOCAL.md` exists, read it first. Its rules, commands,
   thresholds, statuses and paths win over this file; files it points to are part of it.
2. No `LOCAL.md` but `.agents/` exists: create it from the product slots below, filled from
   `AGENTS.md`, `.agents/tools/`, `.agents/flows/` and `.agents/roles/*/RULES.toon`. Write
   `TODO (verify)` for anything unconfirmed; don't invent. Tell the user in one line.
3. No `.agents/`: don't scaffold; run generically and ask for the missing product facts.
4. Global install if missing: `python .agents/tools/skill_sync.py --install-global --json`, else
   copy `SKILL.md` + `references/` (not `LOCAL.md`, `state/`, `outputs/`).

## Loop (summary; full steps in `references/flow.md`)

1. Prepare: fetch the item, its raw source and open editor notes; read 2-3 sibling items of the
   same type (title, opening, FAQ, CTA, meta pattern).
2. Plan keywords: key1-key4 content-specific and buyer-intent; key5 exactly one from the approved
   list; no clash with other pages.
3. Write (writer agent): only from the source; answer every editor note. The brief carries the
   target table from quality-rules verbatim; the judge scores with the same table.
4. Auto score: the product score tool returns no errors and KPI >= 80%.
5. Judge (separate agent): claim -> source table, remove unsourced facts, hunt leaks, score
   SEO / GEO / AEO / FISHING / TRUST 0-100 with a verbatim quote each. All five >= 80, or a
   concrete revision list.
6. Revise (default max 3 rounds, stop on stagnation), then deliver to the human-review status.
   Failed items are reported, not delivered.

## Principles

- The coordinator manages, it doesn't write: it splits work, briefs agents and verifies every
  output with a command it runs itself. An agent's "done" is not evidence.
- Agent budget 5-10 per batch; parallel agents get disjoint file scopes.
- The user's editor note beats a rule; apply it and report the conflict.
- A new editor lesson becomes a principle first (in `LOCAL.md` or the role `RULES.toon`); add a
  hard tool gate only where breaking it causes real harm. Too many rules make robotic text.
- Publishing is a human action. Writing to a CMS, tracker or other external system, and any git
  push, needs the user's explicit approval first, because those changes are public.

## Harness

| Concept | Claude Code | Codex | Antigravity/Gemini |
|---|---|---|---|
| Writer / judge | `Agent` subagents: writer strongest (opus), judge a different tier (sonnet); no writing on haiku | spawned sub-agents or separate `codex exec` runs, writer strongest tier, judge different tier | Agent Manager agents, same split |
| Judge isolation | Judge gets draft + source + rubric only, returns JSON in its final message, writes no files | Read-only run, output to stdout | Read-only agent, output as message |
| No sub-agents | Writer and judge as separate sequential passes with fresh context; never judge your own draft in the same pass | same | same |

Cursor and MiniMax Code read `~/.claude/skills`, `~/.codex/skills` and `~/.agents/skills`;
OpenBot imports zipped skills. Model names are defaults; `LOCAL.md` may pin others.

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

## Templates and scripts

Templates (copy and fill, never edit in place): `templates/content-brief.toon` (brief),
`templates/writer-prompt.toon` (writer prompt and output format), `templates/judge-report.json`
(five scores, blockers, checks), `templates/revision-note.toon` (revision request with
no-regression proof and +14/+28 plan), `templates/publish-checklist.toon` (final gate).

Scripts (stdlib, `--json` with `status` ok/warn/fail, `--selftest`, read-only unless `--write`):

| Script | Use |
|---|---|
| `scripts/brief_builder.py` | Fill the brief from title, keywords, sources (`--write` saves) |
| `scripts/keyword_density.py` | Keyword count, density, first-100-words presence |
| `scripts/readability_score.py` | Flesch score, sentence and paragraph length |
| `scripts/leak_check.py` | Placeholders, TODOs, prompt text, local hosts, secret-like strings |
| `scripts/revision_diff.py` | Compare two versions: similarity, headings and links lost or added |

Reusable records are TOON; public copy keeps its native format. TOON helpers use the shared
codec in the sibling welcome skill, so install both together.
