# Judge rubric: SEO / GEO / AEO / FISHING / TRUST

Read this when you run or brief the judge agent, or when a score needs interpreting.
The judge gets the draft, the source, this rubric and the score-tool output, and
nothing else. It never edits text and writes no files.

## Dimensions (each 0-100, pass >= 80)

| Dimension | Measures |
|---|---|
| **SEO** | key1 in title, H1, opening and meta; question-form H2/H3 where natural; keywords at natural frequency (no stuffing); unique meta description; descriptive image alt; useful internal links; title/meta length limits; key1 owned by one page only. Numeric limits: target table in quality-rules.md. |
| **GEO** | Facts an AI engine can quote and verify (date, number, official source name); an extractable list or table; sections open with a concrete entity name, not a vague pronoun; schema set complete and consistent with the page. Stuffing lowers the score. |
| **AEO** | Each main section opens with a self-contained direct answer; the first body paragraph answers the main query and carries key1; FAQ answers are 40-60 words with the answer in the first sentence; FAQ maps to real search questions and matches FAQ JSON-LD exactly. |
| **FISHING** (hook/CTR) | Title and meta serve search intent and conversion; they use the wording of the page's top queries; no panic, clickbait or fake urgency; the first sentence catches the reader's real question; siblings do not share one title/meta pattern; the closing CTA invites a next step and links to the contact page and one relevant sibling. |
| **TRUST** (E-E-A-T) | Every claim exists in the source or a named official source; dates and sources correct; no stale price or campaign promise; contact data only as in the source; no leaks; protected fields (reviews, approved bodies, locked H1/URL) untouched. |

## Output contract

```json
{"scores": {"SEO": 84, "GEO": 81, "AEO": 86, "FISHING": 80, "TRUST": 90},
 "evidence": {"SEO": "verbatim quote from the draft", "...": "..."},
 "claims": [{"claim": "Applications close on 1 March", "source": "official page, section 'Dates'"}],
 "revisions": {"FISHING": ["Change title 'Everything about X' to 'X: requirements, cost and steps'"]}}
```

- A score without a verbatim quote from the draft is invalid.
- Revisions are concrete: "change this sentence/heading to ...", never "improve the title".
- Build the claim -> source table first; remove or flag every unsourced fact.
- If the score tool returned any `errors`, no dimension may exceed **79**.
- An unresolved editor note caps its dimension at **70**.
- Judge noise is about +-6 points; a score oscillating around 80 across rounds
  is reported to the user, not forced.

## Scoring anchors

| Range | Meaning |
|---|---|
| 90-100 | Nothing a human editor would change in this dimension |
| 80-89 | Pass; minor polish only |
| 70-79 | One clear defect, or an unresolved editor note |
| < 70 | Several defects, or an unsourced / leaked fact (TRUST) |

## Examples

| Dimension | Weak (<= 70) | Strong (>= 85) |
|---|---|---|
| SEO | Title "Services" with key1 only in a footer sentence | Title and H1 carry key1; first paragraph repeats it once, naturally |
| GEO | "It depends on many factors and changes often." | "The application fee is 120 EUR (official fee page, checked 2026-01)." |
| AEO | FAQ answer starts "Great question! There are many things..." | FAQ answer's first sentence is the answer, then 2-3 supporting sentences, 40-60 words |
| FISHING | "Don't miss this! Last chance!" | "X in Y: requirements, cost and timeline" matching the top query wording |
| TRUST | States a deadline the source never mentions | Every number traceable in the claims table; contact data copied from the source |

## Calibration

Give the judge the last ~20 editor notes or the local lessons table as examples
and have it penalise the errors they point to. Typical recurring errors: wrong
reader, panic or generic title, source parentheses in the text, summary repeated
in the FAQ, forced FAQ, one meta pattern across siblings.
