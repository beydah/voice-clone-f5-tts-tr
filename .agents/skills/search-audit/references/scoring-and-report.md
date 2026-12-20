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

## DOCX/PDF report build (moved from SKILL.md)

### Setup

**Do not run `npm install` as a separate step.** Check whether `docx` is already available first, and only install if missing. Do this in a single combined bash command so it counts as one tool call:

```bash
node -e "require('docx')" 2>/dev/null || npm install -g docx
```

**Then immediately write and run the full report script in the next tool call — do not pause, do not add intermediate steps.** Write the complete JS to a file and execute it in one shot.

### Report design

The report should look like a premium agency deliverable — clean, modern, and visually structured. Use this design system:

**Color palette:**
- Navy header/cover: `1B2A4A`
- Accent blue: `2563EB`
- Score green (8-10): `16A34A`
- Score amber (5-7): `D97706`
- Score red (1-4): `DC2626`
- Light gray background for alternating table rows: `F8F9FA`
- Medium gray for borders: `E2E8F0`
- Dark text: `1E293B`
- Light section background: `EFF6FF`

**Typography:** Arial throughout. Title 36pt bold, H1 24pt bold, H2 18pt bold, H3 14pt bold, body 11pt, footer 9pt.

**Page setup:** US Letter (12240 x 15840 DXA), 1-inch margins on all sides. Content width: 9360 DXA.

### Report structure

Build the report in this order:

#### 1. Cover page (separate section, no header/footer)

Full-page navy background (`1B2A4A`). Keep it clean and simple — everything fits on one page. Use `spaceBefore`/`spaceAfter` on paragraphs to vertically center the content block.

**Top spacer:** ~1800 DXA of space (navy paragraph) to push content toward the center.

**Content (all centered):**
1. Site domain in white, 36pt bold — the hero element
2. "SEO / GEO / AEO Audit Report" in light blue (`93C5FD`), 18pt — subtitle
3. Audit type: "QUICK AUDIT" or "FULL AUDIT" in white, 11pt, with 400 DXA space after
4. Score table — a simple 3-column table, full width, no visible outer border:
   - Each cell: colored background based on score (green `16A34A` for 8-10, amber `D97706` for 5-7, red `DC2626` for 1-4), with generous top/bottom cell margins
   - Row 1: dimension label ("SEO", "GEO", "AEO") in white, 10pt bold, centered
   - Row 2 (same cell, second paragraph): score number in white, 36pt bold, centered
   - Row 3 (same cell, third paragraph): status word ("Strong", "On Track", "Needs Work") in white, 9pt italic, centered

**Bottom spacer:** ~1800 DXA of space, then attribution in gray (`94A3B8`), 9pt, centered:
- Line 1: Audit date

Page break after cover.

#### 2. Executive summary

Section heading: "Executive Summary" (Heading 1)

A light-blue shaded box (use a single-cell table with `EFF6FF` background) containing:
- One paragraph summarizing the site's overall position in 3-5 sentences — what's strong, what's the most urgent issue, and one key opportunity. Be specific to this site, not generic.

Below the box, the scores table:

| Dimension | Score | Status | Key Takeaway |
|---|---|---|---|
| SEO | X/10 | [color-coded status] | [one-line summary] |
| GEO | X/10 | ... | ... |
| AEO | X/10 | ... | ... |
| **Combined** | **X/30** | | |

Color-code the Score cells: green fill for 8-10, amber for 5-7, red for 1-4.

#### 4. Pages audited

Section heading: "Pages Audited" (Heading 1)

A simple table listing every page fetched: URL | Page Type | Notes (e.g., "Homepage", "Missing H1", "Rich schema detected"). Use alternating row shading.

#### 5. SEO analysis section

Section heading: "SEO Analysis" (Heading 1), with score subtitle.

Sub-sections as Heading 2: Technical On-Page, Content Quality, Structured Data.

For each finding, use a 3-column table: Signal | Finding | Status. Color-code the Status cell (green/amber/red fill with white text: "Good", "Needs Attention", "Missing").

#### 6. GEO analysis section

Same structure as SEO. Sub-sections: E-E-A-T Assessment, Content for AI Synthesis, Technical GEO.

#### 7. AEO analysis section

Same structure. Sub-sections: Featured Snippet Eligibility, Structured Answer Formats, Voice Search Readiness.

#### 8. Priority recommendations matrix

Section heading: "Priority Recommendations" (Heading 1).

A full-width table with 5 columns: Priority | Issue | Dimension | Effort | Impact.

Color-code the Priority column cells:
- 🔴 Critical: red fill (`DC2626`), white text
- 🟠 High: orange fill (`EA580C`), white text
- 🟡 Medium: amber fill (`D97706`), white text
- 🟢 Quick Win: green fill (`16A34A`), white text

#### 9. What's working well

Section heading: "What's Working Well" (Heading 1).

A green-tinted table (`F0FDF4` background) listing genuine strengths with specific evidence from the crawl.

#### 10. Glossary (Full Audit only)

Brief definitions of SEO, GEO, and AEO for clients who may be unfamiliar.

### Headers and footers (all pages except cover)

**Header:** Site domain left-aligned, "SEO / GEO / AEO Audit Report" right-aligned. Separated from content by a navy bottom border (`1B2A4A`, size 8).

**Footer:** Page number right-aligned. Separated by a gray top border.

### Generate the DOCX

```javascript
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
        Header, Footer, AlignmentType, HeadingLevel, BorderStyle, WidthType,
        ShadingType, VerticalAlign, PageNumber, PageBreak, TableOfContents,
        ExternalHyperlink, LevelFormat } = require('docx');
const fs = require('fs');

// ... build document as described above ...

Packer.toBuffer(doc).then(buffer => {
  fs.writeFileSync('<output-dir>/search-audit-[domain]-[date].docx', buffer);
  console.log('DOCX written');
});
```

### Validate (if the docx skill's validator is available in this environment)

If a `docx` skill with an `office/validate.py` validator in its scripts folder is installed, run it against the generated file and fix/regenerate on failure. If no such validator is available in this environment, skip this step — it is a nice-to-have, not a hard requirement.

### Convert to PDF

Use whatever headless document-conversion tool is available in this environment (e.g. a bundled `soffice.py`/LibreOffice headless conversion, or an equivalent). If none is available, deliver the `.docx` alone and tell the user PDF conversion wasn't available in this environment.

### Deliver to the user

Use `SendUserFile` (or `present_files`, whichever is available in this environment) to hand over both files.

---
