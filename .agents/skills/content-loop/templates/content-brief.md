# Content brief: {{title}}

- Item id / URL: {{id_or_url}}
- Content type: {{page | post | custom-post-type | tracker-record}}
- Language / locale: {{locale}}
- Audience: {{audience}}
- Search intent: {{informational | commercial | transactional | navigational}}
- Target length: {{min}}-{{max}} words

## Keyword model

| Slot | Keyword | Role |
|---|---|---|
| key1 | {{primary}} | Primary: title, H1, first 100 words, one H2 |
| key2 | {{secondary}} | Secondary: H2 / body |
| key3 | {{secondary}} | Secondary: body |
| key4 | {{long-tail question}} | FAQ question |
| key5 | {{long-tail question}} | FAQ question |

Target density for key1: {{0.5}}% - {{2.0}}%

## SERP note

{{What the top results cover, what they miss, the angle that differentiates this item.}}

## Sources (source fidelity)

| # | Source | What it supports | Fetched on |
|---|---|---|---|
| 1 | {{url_or_document}} | {{claim}} | {{YYYY-MM-DD}} |

Claims without a listed source must not be written.

## Required elements

- [ ] One H1, ordered H2/H3 hierarchy
- [ ] Answer-first intro (40-60 words)
- [ ] FAQ block ({{n}} questions)
- [ ] Internal links: {{n}} to {{target_urls}}
- [ ] Structured data: {{Article | FAQPage | Product | none}}

## Forbidden

- Internal notes, placeholders, tool or prompt text in the body
- Unverifiable superlatives and invented statistics
