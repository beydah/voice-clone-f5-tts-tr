# Publish checklist: {{title}}

Item: {{id_or_url}}  |  Reviewer: {{role}}  |  Date: {{YYYY-MM-DD}}

## Quality gate

- [ ] Judge scores: SEO, GEO, AEO, FISHING, TRUST all >= 80
- [ ] No open blockers in the last judge report
- [ ] leak_check.py reports status ok
- [ ] keyword_density.py reports key1 within range
- [ ] readability_score.py within the target band

## Content

- [ ] Every factual claim traces to a source in the brief
- [ ] Title and meta description written, within length limits
- [ ] One H1, valid heading order
- [ ] FAQ present and answers are self-contained
- [ ] Internal links resolve and use descriptive anchors
- [ ] Images have alt text

## Technical

- [ ] Structured data validates
- [ ] Canonical and language attributes correct
- [ ] Draft or staging flags removed

## Handoff

- [ ] Human review completed by {{name_or_role}}
- [ ] Status set to {{publish-ready}}
- [ ] Revision measurement dates scheduled (+14, +28 days)
