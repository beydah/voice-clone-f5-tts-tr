# AEO Checklist (Answer Engine Optimization)

AEO targets direct-answer surfaces: featured snippets, People Also Ask, AI
answer boxes and voice assistants. Content must be extractable: a question, a
short complete answer, supporting detail.

## 1. Question coverage

- Identify target questions from People Also Ask, autocomplete, support tickets,
  sales calls, Search Console queries. Cover who/what/when/where/why/how and
  comparison ("X vs Y") questions.
- One question per heading (H2/H3) phrased naturally ("How long does X take?").
- Long-tail, conversational phrasing for voice.

## 2. Answer formatting

| Surface | Pattern |
| --- | --- |
| Paragraph snippet | Direct answer of about 40-60 words directly under the question heading, then elaboration |
| Definition | "X is ..." in the first sentence |
| List snippet | Ordered list for steps; bulleted list for options; 5-8 items; parallel phrasing |
| Table snippet | Clean HTML `<table>` with header row for comparisons, specs, prices |
| Video | Chapters/key moments, transcript on page |

Rules: answer first, context after; one idea per paragraph; avoid pronouns that
need earlier context; include units, dates and names.

## 3. FAQ sections

- Real FAQs on the page, visible to users, answers 1-3 sentences with a link to
  depth. Do not hide answers or stuff keyword questions.
- FAQPage markup, if used, matches visible text. Google restricted FAQ rich
  results to well-known government and health sites in 2023 and stopped
  showing FAQ rich results entirely on 2026-05-07 (documentation and Search
  Console / Rich Results Test support removed in 2026). The FAQPage type itself
  is not invalid and other engines may still parse it, but never report FAQ
  markup as a Google rich-result win; mark it low priority. The visible FAQ
  content still matters for users and answer extraction.
- HowTo rich results were removed from Google Search in 2023; keep step content
  as visible ordered lists, and treat HowTo markup as optional.

## 4. Voice search readiness

- Conversational, concise answers readable aloud in under about 30 seconds.
- Local intent: Google Business Profile complete, NAP consistent, `LocalBusiness`
  schema, opening hours, "near me" phrasing in content where genuine.
- Speakable markup (`SpeakableSpecification`) is documented by Google for news
  publishers (limited availability); mention only if relevant and check the
  current documentation.
- Mobile-friendly, fast pages (voice is mostly mobile).

## 5. Entity and trust support

- Author and organization signals (see `geo-checklist.md`).
- Sources cited next to claims; dates visible.

## 6. Checks per page

- [ ] Question heading present, answer immediately below.
- [ ] Answer length in the snippet-friendly range.
- [ ] Lists/tables are real HTML elements, not images.
- [ ] Page type fits the query (guide, comparison, definition, local).
- [ ] No answer hidden in tabs, accordions that load on click, or images.
- [ ] Internal links from related pages with question-like anchors.

## 7. Measurement

- Search Console: queries phrased as questions, impressions on snippet-eligible pages.
- Manual SERP checks for target queries: who owns the snippet and its format.
- Rich Results Test for any markup used (note it no longer tests FAQ).

## Scoring hints

1-3: no question-shaped content, walls of text. 4-5: some definitions, no
structure. 6-7: question headings and some lists. 8-9: consistent answer-first
format, FAQs, tables, voice-friendly. 10: owns snippets for target queries.

Last verified: 2026-12-06

Sources:
- https://developers.google.com/search/docs/appearance/structured-data/faqpage
- https://developers.google.com/search/updates
- https://developers.google.com/search/docs/appearance/structured-data/search-gallery
- https://developers.google.com/search/docs/appearance/ai-features
