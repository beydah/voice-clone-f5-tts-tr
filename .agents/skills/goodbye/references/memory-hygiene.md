# Memory Hygiene

Rules for scanning and improving `MEMORY.toon` files (project, role and
harness auto-memory) during `goodbye` Step 1.

## What belongs in memory

| Keep | Drop |
| --- | --- |
| Decisions and the reason behind them | Step-by-step logs of what was done |
| Gotchas that cost time to rediscover | Facts readable from code or git in seconds |
| Stable user preferences and working rules | Temporary state ("currently debugging X") |
| Pointers to where things live | Secrets, tokens, personal data |
| Open items with an owner or trigger | Items already closed in the changelog |

## Format

- One dated entry per decision: `## YYYY-MM-DD` then one or two lines: decision, reason.
- Project/role `MEMORY.toon` is **append-only**: add entries, never rewrite old ones.
  A correction is a new dated entry that supersedes the old one by reference.
- Auto-memory indexes stay one line per entry, short, link to the detail file.
- Convert relative dates ("yesterday", "next week") to absolute dates.

## Hygiene checks

1. **Stale**: an entry names a file, tool or command that no longer exists. Add a
   superseding entry (append-only files) or fix the line (index files).
2. **Duplicate**: two entries say the same thing; keep the better one, link the other.
3. **Contradiction**: two entries disagree; do not pick a winner without
   evidence. Report as `needs_review` and ask.
4. **Missing**: this session produced a gotcha, a "why", a new rule or skill that
   is written nowhere. Add it to the most suitable existing file.
5. **Oversized**: an index with long prose; move detail into a topic file.
6. **Secrets**: never write values; note file name and risk only.

## Limits

At most 5-8 concrete fixes per run. Verifiable corrections only; no deleting
sections, no reinterpreting decisions, no closing an open decision. List each
edit in the hand-off as `file:line - before -> after - reason`.

## Cross-check before suggesting an "open" item

An item that looks open may already be closed. Search `MEMORY.toon` and the
changelog for the topic; if a closure record exists, do not suggest it.
