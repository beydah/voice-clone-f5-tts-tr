---
name: content-loop
description: Research, write, revise or audit source-grounded articles, portfolio and service content with editorial quality and search-readiness checks. Use for content-loop or content-quality-loop requests, not ordinary code fixes.
---

# Content loop

Resolve the target repository and its instructions before reading content. Reuse its language, publishing model and accepted design. This skill supplies an editorial workflow, not permission to publish, change account access or copy another organization's records.

Use [workflow](references/workflow.md) for the research → draft → preflight → independent review → handoff cycle. Apply [quality rules](references/quality-rules.md) throughout writing and review, use [scorecard](references/scorecard.md) for the five editorial dimensions, [draft schema](references/draft-schema.md) for machine-readable inputs, and [engagement](references/engagement.md) when improving hooks and reader retention. Read only relevant references.

## Modes

- **Archive import:** preserve every requested source item, its original text/provenance/status and actual language editions. Importing a draft is not editorial approval or publication. Report coverage and unresolved blocks; do not fabricate a quality pass. Keep source HTML/backups private.
- **Write/revise:** establish intent and sources, produce a readable edition, run preflight, then obtain independent review when authorized and available. Target at least 80/100 in each dimension, not an average that hides a failed TRUST score. Missing independent review remains `needs_review`; deliver the requested draft with this limitation rather than blocking all progress.
- **Audit:** report defects with exact examples and sources. Deterministic checks cannot certify truth, originality, search demand or editorial quality.

## Shared quality gate

The former `content-quality-loop` behavior is part of this workflow. Writers and reviewers use the same [quality rules](references/quality-rules.md) and [scorecard](references/scorecard.md). A mechanical check cannot certify factual accuracy or replace an independent review. Do not publish or update a live CMS from a passing score.

## Local tools

The standard-library CLI is self-contained:

```text
python scripts/content_loop.py --root TARGET --json audit --draft FILE
python scripts/content_loop.py --root TARGET --json judge --draft FILE --review REVIEW --round 1
python scripts/content_loop.py --root TARGET --json deliver --draft FILE --review REVIEW --output FILE
```

Paths resolve under the explicit target, never the installation directory. `audit` and `judge` are read-only; `deliver` creates a local `review_pending` artifact only and refuses overwrite. No command reads credentials, calls a network service or publishes. Use the target's ignored producing-skill output area for private drafts/reviews.

## Invariants

- Keep claims, source evidence and editorial judgments distinct. Verify changing technical, legal, medical, financial and pricing claims with current primary sources before publication.
- Do not invent keyword volumes, experience years, customer outcomes, prices, citations, review quotes or verification dates. Preserve honest uncertainty.
- FISHING means useful hooks, clear information scent, readable structure and relevant next steps. It is not phishing, panic, clickbait or forced time-on-page.
- Avoid keyword repetition quotas, word-count padding and mandatory irrelevant FAQ/schema blocks. Match structured data to visible content and the real entity type.
- Keep unfinished translations absent from that locale's listings, routes, sitemap and hreflang. Do not silently present the source language as a translated edition.
- Bound revisions to three rounds; stop on stagnation or loss of naturalness. A mechanical score never substitutes for an independent reviewer.
- Use delegated writers/reviewers only when delegation is authorized. Do not label self-review independent. Never inherit another project's model locks, agent quotas, account bindings or publication permissions.
- Complete authorized work without repeating approvals already supplied by the user. Publication scope remains the user's decision, regardless of editorial scores.

## Output

Return what changed, source coverage, deterministic findings, each reviewed dimension with evidence, actual review/publication state and unresolved limitations. Do not call drafts published or algorithmic checks fact-checking. Skill instructions stay English; generate content and reports in the user's language.
