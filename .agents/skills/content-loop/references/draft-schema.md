# Portable draft and review contracts

Draft JSON:

```json
{
  "title": "Specific truthful heading",
  "description": "What the reader can expect",
  "body": "Opening answer.\n\n## Useful section\n\nEvidence and example.",
  "locale": "tr",
  "author": "writer-identity",
  "primary_keyword": "optional natural topic",
  "sources": [{"id": "s1", "url": "https://primary.example/document", "verified_at": "2026-11-03", "excerpt": "Relevant source evidence"}],
  "claims": [{"text": "Exact material claim in the draft", "source_ids": ["s1"]}],
  "structured_data": {"@type": "Article"}
}
```

`body_markdown`/`body_tr`, `title_tr` and `summary_tr` are accepted import adapters. The archival source remains authoritative. Source URLs/excerpts must be real; the CLI validates references, not remote truth. A source observation date is not proof of continued accuracy.

Review JSON:

```json
{
  "reviewer": "independent-reviewer-identity",
  "scores": {"SEO": 84, "GEO": 82, "AEO": 85, "FISHING": 83, "TRUST": 86},
  "evidence": {
    "SEO": ["Exact text from title, description or body"],
    "GEO": ["Exact draft quote"],
    "AEO": ["Exact draft quote"],
    "FISHING": ["Exact draft quote"],
    "TRUST": ["Exact draft quote"]
  },
  "revisions": {"TRUST": ["Concrete correction when needed"]}
}
```

Review identity must differ from the writer when supplied. Matching labels alone do not establish independent work; report the actual process. `deliver` requires passing preflight/review and writes a new local object with `status=review_pending`. It never sends data, modifies a remote record or grants publication rights.
