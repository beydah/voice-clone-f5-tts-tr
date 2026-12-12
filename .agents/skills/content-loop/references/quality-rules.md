# Content quality rules (generic)

Measure: **few rules, natural text.** Numeric gates block only where breaking
them really causes harm; the rest is the writer's judgement. Numbers below are
defaults; LOCAL.md may override any of them. The **shared block** (section 1)
goes verbatim into the writer brief and the judge check: writer and judge never
use different thresholds, and a number not in the block cannot be blocking for
either side.

## 1. Shared block (writer brief = judge check)

### 1.1 Source fidelity
- No fact absent from the source (raw text, official site, given brief): number,
  fee, date, location, course/program name, duration, capacity, accreditation,
  campus, contact data.
- The judge extracts every fact into a **claim -> source** table. An unsourced
  claim is deleted or left to the editor with a "to verify" flag; the writer
  never verifies its own draft.
- Unsourced generalisations ("some schools", "often") are forbidden.
- Numbers are copied exactly: not rounded, not softened to "many".

### 1.2 Measurable target table
| Metric | Target | Type |
|---|---|---|
| Total words (body + FAQ) | 1000-2000 | Warning (short content 500-750 accepted with reason) |
| H2 count | 5 | Warning |
| H3 count | 10 | Warning |
| Question headings outside FAQ (H2/H3 ending in ?) | 5 | Warning |
| FAQ answer | 40-60 words | Blocking |
| SEO title | <= 60 characters | Blocking |
| Meta description | about 120-158 characters, key1 in first 60 | Warning |
| Passive sentences | < 8% | Warning |
| Transition words | >= 35% of sentences | Warning |
| Sentences > 20 words | < 25% | Warning |
| Paragraph / section without subheading | <= 150 / <= 300 words | Warning |
| Same first word in consecutive sentences (headings included) | max 2 | Warning |
| key1 / key2 / key3 / key4 / key5 occurrences | 10 / 9 / 8 / 7 / 6 (+-1) | Warning |
| Schema types | BreadcrumbList, Organization, Service, WebSite, FAQPage | Blocking (missing type) |

Structure and length targets are **never forced**: if content is naturally
short, the writer states why and the judge may accept it. No filler sentence to
hit a number.

### 1.3 Keyword model
- **key1-key4:** content-specific, most searched, conversion-oriented (what a
  person ready to buy/apply types). No aimless, purely informational keyword;
  one-line reason each ("who searches it and why").
- **key5:** exactly **one** term from the approved keyword list. Never a second.
- **No clash:** the same key5 or key1 is never assigned to two pages; the tool or
  coordinator checks site-wide assignments.
- key1 appears in title, H1, first paragraph and meta description; elsewhere
  repetition stays natural (stuffing is penalised). SEO-plugin focus keyword = key1.
- No year, no "cheap", no negative-list term (free, guaranteed, etc.); no
  internal process name nobody searches. Frequency is a warning: if it does not
  fit naturally, change the keyword set, do not force the sentence.
- Keywords and JSON-LD live in their own fields, never embedded in the body.

### 1.4 Leak ban
- Editor notes, instructions, bracket placeholders (`[...]`, `((...))`, `TODO`),
  judge comments, "to verify" markers never reach the text.
- Template phrases are forbidden: "our list", "listed on <site>", "see the list
  above", and any sentence telling the reader how the content was produced.

### 1.5 Publishing hygiene
- If the SEO plugin computes a live score (e.g. Yoast), wait until analysis
  finishes (>= 25 s) before saving and re-read the score after saving.
- Parse schema JSON to validate it; every FAQ schema question must be visible on
  the page.
- No AggregateRating / self-serving Review markup.

## 2. Source and accuracy

- **Current-info exception:** if a source fact has clearly changed (official
  procedure, rule), update it with a few (about 5) searches; list them in a
  separate field (e.g. `research_sources`), never in the body.
- **Source conflict:** the official body wins; record the conflict in a
  separate warnings field for the editor (max 5 items, short).
- **Attribution:** no vague attribution ("according to sources", source
  parentheses). Whether naming an official body ("the consulate states") is
  required or forbidden is product-specific: see LOCAL.md.
- **No invented contact data;** send the reader to the contact form only.
- Leave uncertain structured-data fields empty; never invent.
- **Fee freshness:** fees come only from a dated source record; re-verify when
  the record is older than 30 days, otherwise do not state the amount.
- **Current name and status:** use the entity's current name (old name at most
  once); a closed entity is written in past tense and marked as closed.

## 3. Reader and tone

- The text serves the reader's decision; detail without decision value gets at
  most one sentence or nothing.
- Name the reader correctly and keep one name for them throughout (parent for
  junior programmes, institution on B2B pages). Safety language for minors is
  soft (no surveillance connotation).
- Natural language: no half sentences, no verbless sentences, no calques, no
  personified institutions, no rare/official words where everyday ones exist,
  no em dash.
- **Year policy:** content should not age. A year appears only with a dated fact
  from the source; year-bound info (fees, dates) sits in one year-titled
  section; no past year in title or meta; no year added to a title unless the
  body carries that year's information (fake freshness).
- **No single example, no exact duration** in general text; give ranges.
- **Answer first:** the body's first paragraph is a 25-80 word plain answer
  carrying key1; each H2 opens with a self-contained direct answer.
- An abbreviation in the title is spelled out at its first body occurrence.
- CTA invites doing it together, gives the reader no homework, is specific to
  the page, comes after the FAQ, and links to the contact page.

## 4. Templates and links

- Never reference template elements ("pick from the list above"); the page's own
  form may be mentioned.
- Do not repeat in the body a list/table the template already prints.
- No irrelevant cross-sell; a paragraph ends on its own topic.
- **Internal links:** only to pages that help the reader's task; descriptive
  anchors (never "click here"); defaults: >= 3-5 distinct targets (warning),
  <= 2 per section, <= 1 per paragraph, same link <= 2 times, about <= 3 per 500
  words; no links to closed or 404 pages (use the nearest live parent). Links
  are part of sentences, not a "related links" dump.
- No external links in the body except named official sources if LOCAL.md
  allows them.
- **Hub/list pages** explain the topic; they do not become one entity's profile,
  do not carry entity images or price tables, mention an entity in at most one
  sentence + link.
- **Intent ownership:** a commercial query belongs to one page; others link to
  it. Informational question titles ("Is X in Schengen?") belong to blog posts;
  service pages keep service intent and link both ways with consistent anchors.

## 5. Headings

- H1 and headings use the phrase the reader would type into a search engine. No
  one-size-fits-all headings ("Quick Overview", "About", "Things to Know",
  literal "Summary/Highlights/FAQ", "Guide"). The opening H2 is not a copy of the
  H1. No empty heading (every H2/H3 has body text).
- **One pattern per content type.** Same-type pages share one title pattern; the
  distinguishing variable (entity, city, exam, country) comes first. Look at 2-3
  same-type titles before writing. Category names as on the site.
- If the theme prints the H1, the body starts at H2.

| Type (example) | Pattern | Example |
|---|---|---|
| Entity profile | `[Entity] [City] [Service]` | Example Academy London English Course |
| Exam/concept | `[Name]: What Is It? [2-3 distinguishing topics]` | IELTS: Types, Sections and Scoring |
| Location list | `[Country/City] [Category] Programmes` | Australia English and Business Programmes |
| Hub | `[Site page name]: [scope]` | Special Purpose Programmes: Business, Medicine, Law |

Real patterns per type live in LOCAL.md.

## 6. FAQ and structured data

- FAQ questions **carry the page topic** ("How do I choose a PhD topic abroad?",
  not "How do I choose a topic?"), come from real search intent, vary in form,
  and never have "unknown" as answer. No sentence repeated from the summary.
- Each answer: 40-60 words, first sentence is the answer, its own `<p>`; FAQ,
  highlights and summary items are separate `<p>`/`<li>` elements (a single
  text block reads as one paragraph to readability tools).
- FAQ JSON-LD matches the visible FAQ word for word.
- Rules apply to body + FAQ + JSON-LD together.

## 7. Originality

- Do not reuse siblings' title, opening, FAQ, meta or CTA pattern; no sentence
  that would still fit if the entity name were swapped (n-gram overlap tools may
  warn above about 25%). Rewording a template sentence is not enough: write
  different information.
- Move 1-2 concrete source details into title and opening.
- Do not write sections the source has no content for; keep the source's own
  section skeleton when revising.
- Meta description gives the page's most concrete answer (a number if the body
  has one) in one natural sentence.

## 8. Filler test (last read)

Delete each paragraph's last sentence; if the paragraph is still complete, that
sentence was filler: remove it.

## 9. Judge checklist

Any item in the wrong direction pushes the named dimension below 80.

| # | Question | Dimension |
|---|---|---|
| 1 | Are keywords from the page's own topic; does key1 sit in title, meta, first paragraph and one H2; does it clash with another page? | SEO |
| 2 | Does each H2's first paragraph give a self-contained direct answer? | AEO |
| 3 | FAQ answers 40-60 words, answer-first, topic-bearing, identical to FAQPage JSON-LD? | AEO/SEO |
| 4 | Do sections open with a concrete entity name, not "This/It"? | GEO |
| 5 | Is there at least one extractable list or table? | GEO |
| 6 | Claim -> source table complete; unsourced facts removed or flagged? | TRUST |
| 7 | Any leak, placeholder, vague attribution, source parenthesis, invented contact data, template reference, AggregateRating? | TRUST |
| 8 | Any past year in title/meta, single-entity example, exact duration, stale price/campaign? | TRUST |
| 9 | Any off-topic cross-sell, filler, fake urgency, clickbait? | FISHING |
| 10 | Does the title follow the type pattern and differ from siblings; do title/meta use the top query's wording? | FISHING/SEO |
| 11 | Closing: contact link and a keyword-anchored link to a relevant sibling? | FISHING |
| 12 | Does the score tool return `errors: []`? If not, every dimension <= 79. | all |
| 13 | Revision: every editor note answered in `note -> change / why not`? | TRUST |
| 14 | Protected content untouched (customer reviews, approved bodies, locked H1/URL)? | TRUST |

## 10. Good / bad examples

| Error | Bad | Good |
|---|---|---|
| Irrelevant cross-sell | Application paragraph ends "our other programmes are also worth a look" | Paragraph ends on its topic |
| Template reference | "Choose from the country list above" | Not mentioned |
| Invented contact | "write to campaign@example.com" | Only the contact form link |
| Single example | "as at school X" | General statement |
| Exact duration | "6 weeks from application to result" | "usually between 2 weeks and 2 months" |
| Topic-less FAQ | "Is consulting paid?" | "Is language school enrolment consulting paid?" |
| Wrong reader | "your school" on an institution page | "your institution" |
| Year | "2025 discounts" | No year |
| Vague attribution | "According to the official site, the process has 3 steps" | "The process has 3 steps" |
