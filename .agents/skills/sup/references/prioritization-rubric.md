# Prioritization Rubric — Major vs Minor

Used when there are more than five candidate rows (yesterday) or more than five
possible tasks (today). Major items win; minor ones fill only when majors run out.

## Classification

| Major | Minor |
| --- | --- |
| Visitor or user-visible behaviour change | Refactor, renaming, folder layout |
| New feature, new content, new publication | Comment or docs-only change |
| Fix of a production bug | Test-only change |
| Data-accuracy or performance fix | Formatting, dependency bump |
| Security or compliance fix | Tooling or script tidy-up |
| Work that unblocks others | Internal notes |

## Scoring for ties (0-2 each, higher first)

| Factor | 0 | 1 | 2 |
| --- | --- | --- | --- |
| User impact | none | internal | visible to users |
| Urgency | can wait | this week | breaking now |
| Evidence | guess | indirect | direct (log, diff, test) |
| Effort fit | days | hours | under an hour |
| Unblocks others | no | maybe | yes |

Sort by total; break ties by urgency.

## Today-specific filters

1. **Why today** must have an answer: left half-done, failing in production, or
   blocking the next job. No answer means no row.
2. **Cross-check stale items.** Search `MEMORY.toon` and the changelog for the same
   topic; if a closure record exists, do not suggest it and note the staleness
   in one line.
3. **No large refactors or audits.** Those belong to `/welcome`, `/plan-loop`
   or `/goodbye`.
4. Do not suggest work the user rejected or asked not to hear about.

## Merging

Several commits of one piece of work become one row. Two small related fixes may
merge; two unrelated majors never do.

## Labelling

If fewer than five majors exist, fill with minor rows and mark each "(minor)" in
the What cell.
