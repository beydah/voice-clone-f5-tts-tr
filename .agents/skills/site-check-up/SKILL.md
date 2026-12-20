---
name: site-check-up
description: >
  Multi-site health check: crawls N sites x M major pages (default 25 per site, chosen from each
  sitemap) and measures page errors (4xx/5xx, soft 404, empty or unstyled pages, missing assets),
  design problems (horizontal overflow, broken images, visual issues found by cheap reviewer
  sub-agents from screenshots), console/JS errors, performance (TTFB, LCP, CLS, page weight) and
  spelling candidates; produces a per-site HTML report with evidence screenshots and action items.
  Use for "/site-check-up", "check the sites", "site check up", "health check our websites",
  "crawl these sites for errors", "are our sites broken". Not an SEO/GEO/AEO ranking audit of one
  site (use search-audit), not server or container incidents (use ops-triage), not a design
  critique of one interface (use ui-optimization). A project LOCAL.md (site list, dictionaries,
  report title, publish target) overrides this file.
---

# site-check-up

Python measures, cheap sub-agents judge screenshots, the calling model orchestrates and
verifies. Screenshots never enter the manager's context; reviewers return JSON files, not prose.

## Before the first request

- Read `LOCAL.md` (sites, pages per site, dictionaries, report title, publish target).
- Read `references/safety-and-severity.md`: its stop rules apply to every run, because the
  crawl hits production servers.
- Harnesses: Claude Code, Codex and Antigravity/Gemini run this from `.agents/skills/` or their
  global folder (`~/.claude/skills`, `~/.codex/skills`, `~/.gemini/antigravity/skills`). Cursor
  and MiniMax Code read `~/.claude/skills`, `~/.codex/skills`, `~/.agents/skills`; OpenBot
  imports zipped skills. Reviewer tier: smallest model (haiku / sol / flash_lite).

Paths: `RUN = .agents/skills/site-check-up/outputs/<YYMMDD>/` (one folder per run),
`S = .agents/skills/site-check-up/scripts`.

## Workflow

1. Config. On first use copy `templates/config.example.json` to `state/config.json` and ask one
   round of at most 5 questions: sites, pages per site, spelling languages/word lists, report
   title, which checks. Project answers go to `LOCAL.md`.
2. Select pages and get approval. Per site:
   `python .agents/tools/site_page_select.py https://<site>/sitemap.xml --limit 25 --json`.
   Put each `selected` array under `sites.<name>.pages` in `RUN/selection.json`
   (shape: `templates/selection.example.json`). Show a site x section table and wait for
   approval before crawling.
3. Measure (serial, background-friendly):
   ```bash
   python $S/http_probe.py    --selection RUN/selection.json --out-dir RUN --delay 3 --json   # stdlib
   python $S/browser_audit.py --selection RUN/selection.json --out-dir RUN --delay 3 --json   # Playwright, optional
   python $S/spell_check.py   --probe RUN/probe.jsonl --out RUN/spell.json [--dict words.txt] --json
   ```
   `status: blocked` from either crawler means stop everything and report site, URL and reason.
   Without Playwright `browser_audit.py` returns `skipped`; continue on probe data and say so.
   For head/SEO signals on a few pages: `python .agents/tools/page_head_check.py <url> --json`.
4. Visual review wave (parallel, no network, at most 5 sub-agents, smallest tier). One
   sub-agent per `review_groups` entry, briefed with `templates/reviewer-prompt.toon`; each reads
   its contact sheets (`RUN/sheets/`) and spelling candidates and writes `RUN/review-<n>.json`
   per `templates/review.schema.json`.
5. Browser verification wave (sequential, optional). One sub-agent at a time opens at most
   `browser_pages_per_site` suspicious pages, confirms or drops each finding and lists them in
   `browser_checked`. No forms, logins or payments.
6. Merge, report, deliver:
   ```bash
   python $S/findings_merge.py --dir RUN --json
   python $S/report_html.py --findings RUN/findings.json --out RUN/report.html --title "<title> <YYMMDD>" --json
   ```
   Spot-check 3 findings against their screenshots before delivering.

## Output contract

In chat: per site the critical/high counts and the top 3 actions, plus the report path (or the
published link if `LOCAL.md` names a publish target; save the HTML locally in the same step).
Retests use `templates/retest-report.toon`; worked review examples are the `references/example-*.toon`
files. Reusable records are TOON; the report stays HTML.

## File map

| Path | Purpose |
|---|---|
| `scripts/http_probe.py` | stdlib crawl: status, soft 404, empty page, slow HTML, missing home assets, page text |
| `scripts/browser_audit.py` | Playwright: console/JS errors, overflow, broken images, LCP/CLS/TTFB, screenshots, contact sheets |
| `scripts/spell_check.py` | Mojibake, repeated words, placeholders, unknown words vs. word lists |
| `scripts/findings_merge.py` | Group issues per site, add actions/owners/evidence -> `findings.json` |
| `scripts/report_html.py` | Self-contained HTML report |
| `references/safety-and-severity.md` | Stop rules, severity scale, performance budgets |
| `references/example-*.toon` | Keyboard, link, mobile review and retest report examples |
| `templates/config.example.json` | Run config (sites, limits, review groups) |
| `templates/selection.example.json` | Shape of `selection.json` |
| `templates/review.schema.json` | Reviewer output contract |
| `templates/reviewer-prompt.toon` | Brief for the visual reviewer sub-agents |
| `templates/retest-report.toon` | Retest record after fixes |

Every script supports `--json` (with `status`) and an offline `--selftest --json`.
