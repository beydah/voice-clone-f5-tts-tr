# Table Format

Output contract for `sup`: two tables, exactly five rows each, columns
**When / What / Why / How / Net Value**, plus at most three lines of text.

## Column rules

| Column | Yesterday table | Today table |
| --- | --- | --- |
| When | time or part of day ("09:40", "afternoon") | suggested order and duration ("1st, ~2 h") |
| What | what changed, in plain words, merged across commits | the task, verb first |
| Why | the reason or trigger | why today: half-done, failing in production, blocks next job |
| How | the approach in a few words | the intended approach |
| Net Value | outcome delivered, past tense | expected outcome, future tense |

Cells: about 10 words max, no line breaks, no file lists. Net Value is a
business or user outcome, not a technical one ("pricing info is reliable", not
"edited pricing.py").

## Example

```
## Yesterday (2026-12-05)

| When | What | Why | How | Net Value |
| --- | --- | --- | --- | --- |
| 09:40 | Checkout retries failed payments | Users lost carts on timeouts | Backoff helper in payment client | Fewer abandoned orders |
| 11:15 | Fixed wrong VAT on invoices | Customer complaint | Corrected rounding rule | Invoices are accurate |
| 14:00 | Search results load faster | Slow on mobile | Cached category query | Pages open noticeably quicker |
| afternoon | New pricing page published | Launch request | Copy and layout from brief | Visitors can compare plans |
| 17:30 | Cleaned unused scripts (minor) | Repo clutter | Removed 6 files | Easier maintenance |

## Today

| When | What | Why | How | Net Value |
| --- | --- | --- | --- | --- |
| 1st, ~2 h | Fix failing export test | Red on main since yesterday | Mock the clock | Release unblocked |
| 2nd, ~1 h | Check 404s on new pricing page | Possible broken links | Open page, check status codes | No dead links for visitors |
```

## Below the tables (max 3 lines)

1. The date used if "yesterday" was shifted ("no activity yesterday; Dec 3 used").
2. Skill-copy note if `sup` was added to the repo.
3. Commit and push result ("committed abc1234; push? y/n").

## Rules

- Exactly five rows per table; fewer only when five real items do not exist,
  and then one line says how many were found.
- No row without evidence; mark minor rows as minor.
- No long paragraphs; anything outside the tables defeats the purpose.
- Never put secrets or personal data in cells.
- No activity at all: write "no record found" and go straight to Today.
