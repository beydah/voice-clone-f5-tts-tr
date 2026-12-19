# Scoring Model and Report Template

Used in `search-audit` Steps 4-5. The chat reply stays short; detail goes into
the report file.

## Scoring model

Score each dimension 1-10 (SEO, GEO, AEO). Combined = sum out of 30.

| Score | Meaning | Status word | Colour |
| --- | --- | --- | --- |
| 1-3 | Critical: blocked or invisible | Needs Work | red `DC2626` |
| 4-5 | Below average, big missed opportunities | Needs Work | red/amber |
| 6-7 | Decent foundation, specific gaps | On Track | amber `D97706` |
| 8-9 | Strong, minor refinements | Strong | green `16A34A` |
| 10 | Exemplary | Strong | green |

### How to derive a score

1. Split the dimension into its sub-sections (SEO: crawl/index, on-page,
   content, structured data; GEO: access, entity, E-E-A-T, citable content;
   AEO: question coverage, answer format, FAQ/voice).
2. Rate each signal Good (1), Needs Attention (0.5), Missing (0) based on
   pages actually fetched.
3. Weight: crawl/index and indexability gate everything (a blocked site caps
   SEO at 3); content/intent 30%; technical 25%; structured data 15%; the rest
   by sub-section importance.
4. Convert the weighted share to 1-10 and round.
5. Quick audit: homepage plus up to 6 pages; say that scores are provisional.
6. Cap the score when a signal cannot be assessed (performance, backlinks) and
   list it under "Not assessed, tool needed" instead of guessing.

## Finding record

```
Signal | Finding (quote or URL evidence) | Status | Dimension | Effort | Impact
```

Every finding references a page actually fetched; quote real text.

## Priority matrix

| Priority | Rule |
| --- | --- |
| Critical | Blocks indexing or crawling, wrong noindex/canonical, site-wide failure |
| High | High impact, moderate effort: missing titles/H1, thin key pages, no entity signals |
| Medium | Moderate impact or effort: schema gaps, weak internal links |
| Quick Win | Under an hour, clear benefit: meta descriptions, alt text, add dates |

Effort: Low / Medium / High. Impact: Low / Medium / High.

## Chat recap template

```
## [Site] - [Quick|Full] SEO/GEO/AEO Audit
Pages reviewed: N   Audit date: YYYY-MM-DD

| Dimension | Score | Status |
|---|---|---|
| SEO | X/10 | ... |
| GEO | X/10 | ... |
| AEO | X/10 | ... |

Top 3 priorities: one sentence each, specific.
Biggest strength: one sentence.
Full findings are in the report.
```

## Report template (docx/pdf or Markdown/HTML)

1. Cover: domain, "SEO / GEO / AEO Audit Report", audit type, three score tiles, date.
2. Executive summary: 3-5 sentences (what is strong, most urgent issue, one
   opportunity), scores table with one-line takeaways, combined X/30.
3. Pages audited: URL | page type | notes.
4. SEO analysis: Technical On-Page, Content Quality, Structured Data
   (Signal | Finding | Status tables).
5. GEO analysis: E-E-A-T, Content for AI Synthesis, Technical GEO.
6. AEO analysis: Featured Snippet Eligibility, Structured Answer Formats, Voice
   Search Readiness.
7. Not assessed (tool needed): Core Web Vitals (LCP, INP, CLS; FID is retired),
   mobile rendering, backlinks, indexing coverage, with the tool to use.
8. Priority recommendations matrix: Priority | Issue | Dimension | Effort | Impact.
9. What is working well: strengths with evidence.
10. Glossary (Full audit only): SEO, GEO, AEO in plain words.
11. Method note: pages fetched, date, limits, scores are provisional for Quick.

Design: navy `1B2A4A`, accent blue `2563EB`, status colours above, Arial,
alternating row shading `F8F9FA`, header with domain, footer page numbers.

## Principles

- Specific over generic: name the page and quote the text.
- Never call something missing before checking the whole crawl.
- Calibrate tone: do not invent problems on a healthy site.
- No secrets or personal data in the report.
- Save the report under the output folder with name
  `search-audit-<domain>-<YYYY-MM-DD>`.

Last verified: 2026-12-06

The scoring model is an internal convention, not an official standard. Facts
referenced from other files (Core Web Vitals, bot names, rich-result status)
are verified in those files.

Sources:
- https://web.dev/articles/vitals
