---
name: site-check-up
description: >
  Multi-site health check: crawls N sites x M major pages (default 25 per site, chosen from each
  sitemap) and measures page errors (4xx/5xx, soft 404, empty or unstyled pages, missing assets),
  design problems (horizontal overflow, broken images, visual issues found by cheap reviewer
  sub-agents from screenshots), console/JS errors, performance (TTFB, LCP, CLS, page weight) and
  spelling candidates; produces a per-site HTML report with evidence screenshots and action items.
  Use for "/site-check-up", "check the sites", "site check up", "health check our websites",
  "crawl these sites for errors". A project LOCAL.md (site list, dictionaries, report title and
  publish target) overrides this file.
---

# site-check-up

Python measures, cheap sub-agents judge screenshots, the calling model only orchestrates and
verifies. Images never enter the manager's context; reviewers return **JSON files**, not prose.

Read `LOCAL.md` first (sites, pages per site, dictionaries, report title, where to publish).
Read `references/safety-and-severity.md` before the first request: its stop rules are mandatory.

`RUN = .agents/skills/site-check-up/outputs/<YYMMDD>/` (one folder per run).
`S = .agents/skills/site-check-up/scripts`.

## 0. Config

Copy `templates/config.example.json` to `state/config.json` on first use and ask the user (one
round, at most 5 questions): which sites, pages per site, spelling languages/word lists, report
title, which checks. Store project answers in `LOCAL.md`, not in the canonical files.

## 1. Select pages and get approval

For each site run the kit tool on its sitemap:

```bash
python .agents/tools/site_page_select.py https://<site>/sitemap.xml --limit 25 --json
```

Put each result's `selected` array under `sites.<name>.pages` of `RUN/selection.json` (shape:
`templates/selection.example.json`). Show the user a site x section table and **wait for approval**
before crawling.

## 2. Measure (serial, background-friendly)

```bash
python $S/http_probe.py    --selection RUN/selection.json --out-dir RUN --delay 3 --json   # stdlib
python $S/browser_audit.py --selection RUN/selection.json --out-dir RUN --delay 3 --json   # Playwright, optional
python $S/spell_check.py   --probe RUN/probe.jsonl --out RUN/spell.json [--dict words.txt] --json
```

`status: blocked` from either crawler -> stop everything and report the site, URL and reason.
`browser_audit.py` returns `skipped` without Playwright; continue with probe data only and say so.
For head/SEO signals on a few pages, `python .agents/tools/page_head_check.py <url> --json`.

## 3. Visual review wave (parallel, no network, at most 5 sub-agents, smallest model tier)

One sub-agent per `review_groups` entry, briefed with `templates/reviewer-prompt.toon`. Each reads
its sites' contact sheets (`RUN/sheets/`) and spelling candidates and writes
`RUN/review-<n>.json` per `templates/review.schema.json`.

## 4. Browser verification wave (sequential, optional)

One sub-agent at a time (shared servers) opens at most `browser_pages_per_site` suspicious pages,
confirms or drops each finding and lists them in `browser_checked`. No forms, logins or payments.

## 5. Merge, report, deliver

```bash
python $S/findings_merge.py --dir RUN --json
python $S/report_html.py --findings RUN/findings.json --out RUN/report.html --title "<title> <YYMMDD>" --json
```

Spot-check 3 findings against their screenshots before delivering. In chat: per site the
critical/high counts and the top 3 actions, plus the report path (or the published link, if
LOCAL.md names a publish target; save the HTML locally in the same step).

## File map

| Path | Purpose |
|---|---|
| `scripts/http_probe.py` | stdlib crawl: status, soft 404, empty page, slow HTML, missing home assets, page text |
| `scripts/browser_audit.py` | Playwright: console/JS errors, overflow, broken images, LCP/CLS/TTFB, screenshots, contact sheets |
| `scripts/spell_check.py` | mojibake, repeated words, placeholders, unknown words vs. word lists |
| `scripts/findings_merge.py` | group issues per site, add actions/owners/evidence -> `findings.json` |
| `scripts/report_html.py` | self-contained HTML report |
| `references/safety-and-severity.md` | stop rules, severity scale, performance budgets |
| `templates/config.example.json` | run config (sites, limits, review groups) |
| `templates/selection.example.json` | shape of `selection.json` |
| `templates/review.schema.json` | reviewer output contract |
| `templates/reviewer-prompt.toon` | brief for the visual reviewer sub-agents |

Every script supports `--json` (with `status`) and an offline `--selftest --json`.

## Structured outputs

Use TOON for reusable records and reports. Fill the matching template with verified values. Keep native formats for executable configs, web pages, media, public copy and protocol files. Read older Markdown reports when resuming. Preserve local overrides.

- Templates: `templates/config.example.json`, `templates/retest-report.toon`, `templates/review.schema.json`, `templates/reviewer-prompt.toon`, `templates/selection.example.json`
- References: `references/example-keyboard-review.toon`, `references/example-link-review.toon`, `references/example-mobile-review.toon`, `references/example-retest-report.toon`, `references/safety-and-severity.md`
