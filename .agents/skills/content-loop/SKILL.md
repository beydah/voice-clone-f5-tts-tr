---
name: content-loop
description: Brings one or more CMS content items (pages, posts, custom post types, tracker records) to publish-ready quality through a writer-judge loop scored on SEO, GEO, AEO, FISHING (hook/CTR) and TRUST, each dimension >= 80, then hands the result to human review. Includes the content quality rules (source fidelity, keyword model, headings, FAQ, internal links, leaks, schema). Use when the user says "content-loop", "write/revise this content", "update according to the revision notes", "run these ids through content-loop", or asks to write, revise or judge site content. A repo's LOCAL.md overrides this file.
version: 3
---

# content-loop: writer-judge content loop

Generic method for any CMS content site. Product facts (site names, endpoints,
commands, statuses, keyword lists, brand tone, local thresholds) live only in
the repo's `LOCAL.md`, never here.

| Read | When |
|---|---|
| [references/flow.md](references/flow.md) | Always: roles, threshold, steps, agent budget, verification |
| [references/quality-rules.md](references/quality-rules.md) | Always: shared writer brief and judge checklist, target table |
| [references/brief-template.md](references/brief-template.md) | New item or major revision: keyword key1-key5, SERP note, search-console data, sources |
| [references/judge-rubric.md](references/judge-rubric.md) | When briefing or running the judge, or interpreting scores |
| [references/revision-playbook.md](references/revision-playbook.md) | Editor notes, revising a published item, no-regression proof, +14/+28 day measurement |
| Product overrides | `.agents/skills/content-loop/LOCAL.md` in the working repo |

## Step 0: LOCAL.md and install check (every run)

1. **LOCAL.md overrides.** If `.agents/skills/content-loop/LOCAL.md` exists in
   the working repo, read it first. Every rule, command, threshold, status
   name or path in LOCAL.md wins over this file and its references. Where
   LOCAL.md is silent, this file applies. Files LOCAL.md points to (local
   references, keyword lists, rubrics, flows, tools) are part of it.
2. **No LOCAL.md but `.agents/` exists:** create `LOCAL.md` from the
   "Product slots" list below, filled from the repo's `AGENTS.md`,
   `.agents/tools/`, `.agents/flows/` and `.agents/roles/*/RULES.toon`. Write
   `TODO (verify)` for anything you cannot confirm; never invent. Tell the user
   in one line.
3. **No `.agents/` at all:** do not scaffold; run with this generic version and
   ask the user for the missing product facts.
4. **Global install.** If this skill is not installed for the current harness,
   install it: run `python .agents/tools/skill_sync.py --install-global --json`
   if that tool exists; otherwise copy the repo's
   `.agents/skills/content-loop/` (SKILL.md + references/, not LOCAL.md,
   state/ or outputs/) to the harness skill folder:
   Claude Code `~/.claude/skills/content-loop/`, Codex
   `~/.codex/skills/content-loop/`, Antigravity
   `~/.gemini/antigravity/skills/content-loop/`.

## Loop (summary)

1. **Prepare:** fetch the item, its raw source and open editor notes; read 2-3
   sibling items of the same type (title, opening, FAQ, CTA, meta pattern).
2. **Plan keywords:** key1-key4 content-specific, buyer-intent; key5 exactly one
   from the approved list; no clash with other pages.
3. **Write (writer agent):** only from the source; answer every editor note.
   The writer brief contains the shared target table from quality-rules
   verbatim; the judge scores with the same table.
4. **Auto score:** the product score tool must return no errors and KPI >= 80%.
5. **Judge (separate agent):** builds a claim -> source table, removes unsourced
   facts, hunts leaks, scores SEO / GEO / AEO / FISHING / TRUST 0-100 with a
   verbatim quote per dimension. All five >= 80 or a concrete revision list.
6. **Revise** (default max 3 rounds, stop on stagnation), then **deliver** to the
   human-review status. Publishing is a human action. Failed items are reported,
   never delivered.

## Invariant principles

- The coordinator manages, it does not write. It splits work, briefs agents and
  verifies every output with a command it runs itself. An agent's "done" is not
  evidence.
- Agent budget 5-10 per batch; writer on the strongest model, judge on a
  different (mid-tier) model. Parallel agents get disjoint file scopes.
- The user's editor note beats a rule; apply the note and report the conflict.
- Every new editor lesson becomes a principle first (in LOCAL.md or the role
  RULES.toon); a hard tool gate only where breaking it really causes harm. Too
  many rules produce robotic text.
- Writing to a CMS, tracker or any external system needs the user's explicit
  approval. So does any git push.

## Harness compatibility

| Concept | Claude Code | Codex | Antigravity |
|---|---|---|---|
| Writer / judge / keyword agent | `Agent` tool subagents (writer `opus`, judge `sonnet`, no writing on `haiku`) | spawned sub-agents or separate `codex exec` runs; writer strongest tier, judge a different tier | Agent Manager parallel agents; writer strongest model, judge a different model |
| Judge isolation | judge gets draft + source + rubric only, returns JSON in its final message, writes no files | same: judge run is read-only, output to stdout | same: judge agent read-only, output as message |
| No sub-agents available | run writer and judge as separate sequential passes with fresh context; never judge your own draft in the same pass | same | same |

Model names are defaults; LOCAL.md may pin others.

## Product slots (filled in LOCAL.md)

- Content source (CMS type / REST base / tracker path) and raw-source location
- Commands: fetch, notes, score, judge helper, deliver/push, read-back
- Delivery status and status lifecycle; who may write which status
- Draft folder and backup folder
- Approved keyword list, negative keyword list
- Title patterns per content type; type-specific structural exceptions
- Brand name, tone (form of address), contact URL, forbidden brand names
- JSON-LD nodes already printed by the theme/template
- Local thresholds that differ from the shared target table
- Revision round limit, writer/judge models, credential location (never printed)

## Templates and scripts

Templates (copy and fill, never edit in place):

| File | Use |
|---|---|
| [templates/content-brief.toon](templates/content-brief.toon) | Brief for a new item or major revision: keyword model, SERP note, sources |
| [templates/writer-prompt.toon](templates/writer-prompt.toon) | Prompt for the writer agent, with rules and output format |
| [templates/judge-report.json](templates/judge-report.json) | Judge output shape: five scores, blockers, checks |
| [templates/revision-note.toon](templates/revision-note.toon) | Editor revision request with no-regression proof and +14/+28 day plan |
| [templates/publish-checklist.toon](templates/publish-checklist.toon) | Final gate before human review and publish |

Scripts (stdlib Python; each supports `--json` with a `status` of ok/warn/fail and `--selftest`; read-only unless `--write` is given):

| Script | Use |
|---|---|
| [scripts/brief_builder.py](scripts/brief_builder.py) | Fill the brief template from title, keywords and sources (`--write` to save) |
| [scripts/keyword_density.py](scripts/keyword_density.py) | Keyword count, density and first-100-words presence |
| [scripts/readability_score.py](scripts/readability_score.py) | Flesch score, sentence and paragraph length |
| [scripts/leak_check.py](scripts/leak_check.py) | Placeholders, TODOs, prompt text, local hosts, secret-like strings |
| [scripts/revision_diff.py](scripts/revision_diff.py) | Compare two versions: similarity, headings and links lost or added |

## Structured outputs

Use TOON for reusable records and reports. Fill the matching template with verified values. Keep native formats for executable configs, web pages, media, public copy and protocol files. Read older Markdown reports when resuming. Preserve local overrides.

- Templates: `templates/content-brief.toon`, `templates/judge-report.json`, `templates/publish-checklist.toon`, `templates/revision-note.toon`, `templates/writer-prompt.toon`
- References: `references/brief-template.md`, `references/flow.md`, `references/judge-rubric.md`, `references/quality-rules.md`, `references/revision-playbook.md`
\nTOON helpers use the shared codec in the sibling welcome skill. Install both together.\n