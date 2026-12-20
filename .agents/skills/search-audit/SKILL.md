---
name: search-audit
description: >
  Audits a website for SEO, GEO (visibility in AI search such as ChatGPT Search, Perplexity,
  Gemini) and AEO (featured snippets, voice answers): crawls the site, scores each dimension
  1-10 with evidence, gives a short chat summary and a branded DOCX + PDF report. Use when the
  user gives a URL or domain and asks "audit my site", "check my SEO", "why isn't my site
  ranking", "optimize for AI search", or asks about meta tags, schema markup, llms.txt, AI
  crawler access or answer-engine readiness. Not for page errors, broken layouts, console
  errors or speed across many sites (use site-check-up), and not for writing or revising the
  content itself (use content-loop). A project LOCAL.md overrides this file.
version: 3
---

# Search Audit (SEO / GEO / AEO)

Fetch a site, analyse it as a search and AI-visibility analyst, give a brief verdict in chat
and deliver a polished downloadable report.

## Local override and harness

- Read `LOCAL.md` next to this file (or `.agents/skills/search-audit/LOCAL.md`) first; it wins
  on conflict (site list, output folder, report language, brand colours). Keep repo facts out
  of this canonical file.
- Harnesses: Claude Code (`~/.claude/skills/` or repo `.agents/skills/`), Codex
  (`~/.codex/skills/`), Antigravity/Gemini (`~/.gemini/antigravity/skills/`). Cursor and
  MiniMax Code read `~/.claude/skills`, `~/.codex/skills` and `~/.agents/skills`; OpenBot
  imports zipped skills. Use whatever web-fetch tool the harness offers.
- Sub-agent tiers if you delegate fetching: small = haiku / sol / flash_lite, medium =
  sonnet / terra / flash, large = opus / luna / pro (Claude / Codex / Gemini).
- Global install: `python .agents/tools/skill_sync.py --install-global` when present, else copy
  the folder without `outputs/`.

## Inputs

- A URL or domain (required).
- Scope: ask "Quick Audit (top issues and scores, 1-2 min) or Full Audit (all dimensions,
  5-10 min)?" before fetching anything, unless the message already states the choice.
  Quick = homepage + up to 6 high-signal pages; Full = every meaningful page.

## Workflow

1. Confirm scope (above), then wait for the answer.
2. Crawl: homepage, `robots.txt`, `sitemap.xml`, then key pages in parallel. Crawl order,
   skip list and what to do when pages fail: `references/seo-checklist.md` (Crawl procedure).
3. Analyse every signal as Good / Needs Attention / Missing from pages actually fetched, using
   the checklists:
   - SEO: `references/seo-checklist.md`
   - GEO: `references/geo-checklist.md`
   - AEO: `references/aeo-checklist.md`
   - Structured data: `references/schema-markup.md`
4. Score each dimension 1-10 (1-3 critical, 4-5 below average, 6-7 decent, 8-9 strong, 10
   exemplary) and build the priority matrix: `references/scoring-and-report.md`.
5. Post the short chat summary (format below), then generate the report without asking.
6. Offer next steps: go deeper on one area, audit more pages, compare with a competitor, or
   re-run after fixes.

## Output contract

Chat summary, kept brief; the detail belongs in the document:

```
## [Site] - [Quick/Full] SEO/GEO/AEO Audit
Pages reviewed: [count + list]   Audit date: [date]
| Dimension | Score | Status |   (SEO / GEO / AEO, X/10, Needs Work / On Track / Strong)
Top 3 priorities: one specific sentence each.
Biggest strength: one sentence.
```

Report: `search-audit-<domain-with-hyphens>-<YYYY-MM-DD>.docx` plus the same-named `.pdf`.
Write to the session scratch/output directory if one is given, else `./outputs/`. If the
report is also published as an artifact, save the full HTML to
`.agents/skills/search-audit/outputs/<domain>-<YYYY-MM-DD>.html` in the same step. Design
system, section order, the `docx` setup, validation, PDF conversion and delivery:
`references/scoring-and-report.md` (DOCX/PDF report build). If PDF conversion is unavailable,
deliver the DOCX and say so.

## Principles

- Audit the whole site. Flag something as missing only after checking the crawl; if a Team page
  exists at `/team`, evaluate it instead of recommending one.
- Be specific: name the page, quote the title, cite what you saw. No boilerplate advice.
- Be honest about limits. Core Web Vitals, backlinks, JS rendering and mobile rendering need
  other tools; report them as "not assessed, tool needed" and name the tool (e.g.
  pagespeed.web.dev), never guess.
- Calibrate tone: say so when a site is in good shape; convey urgency without alarm.
- Explain GEO and AEO in a sentence or two if the reader seems unfamiliar.
- The report should read like a paid agency deliverable, not a printout of the chat.

## Templates and scripts

Templates (copy and fill, never edit in place): `templates/audit-report.toon` (report
skeleton), `templates/findings.json` (machine-readable findings, input for `score_report.py`),
`templates/schema-snippets.jsonld`, `templates/robots-ai-bots.txt`, `templates/llms.txt`.

Scripts (stdlib, `--json` with `status` ok/warn/fail, `--selftest`, read-only unless `--write`):

| Script | Use |
|---|---|
| `scripts/fetch_head.py` | Title, meta, canonical, hreflang, Open Graph, H1 |
| `scripts/robots_check.py` | robots.txt groups, sitemaps, AI bot allow/block |
| `scripts/sitemap_check.py` | Sitemap validity, duplicates, lastmod, `--probe N` |
| `scripts/jsonld_extract.py` | Extract and sanity-check JSON-LD |
| `scripts/score_report.py` | Scores from findings.json (`--write` stores them) |

Reusable records and reports are TOON (fill the matching template with verified values);
web pages, configs and public copy keep their native formats. Older Markdown reports may be
read when resuming.
