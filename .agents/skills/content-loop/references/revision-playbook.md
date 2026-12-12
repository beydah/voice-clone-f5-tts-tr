# Revision playbook

Read this when an editor note arrives, when a published item is revised, or when
planning measurement after publishing.

## 1. Text defect or sync gap?

Before editing, search the phrase the note points to in the local draft and in
the live record.

| Local | Live | Diagnosis | Action |
|---|---|---|---|
| present | present | real content defect | surgical fix, then deliver |
| absent | present | sync gap (fix never published) | do not rewrite; push the local version (with approval) |
| present | absent | live edited by hand | align local to live, report the difference |

For revisions of a published item, always start from the live record, not an old
draft.

## 2. Revision notes (editor notes)

- A quoted text in a note marks the location; an image note means the image is fixed.
- The user's editor note beats a general rule; apply it and report the conflict.
- The writer answers **every** note in a table:

| Note | Change or reason unchanged |
|---|---|
| "Opening is generic" | Rewrote first sentence to answer the query directly |
| "Remove price" | Unchanged: price is in the official source (link), kept with date |

- The judge checks that previously noted errors did not return.
- "Rewrite completely" means: fetch the live record first, then rewrite fully.

## 3. No-regression rule

Default is surgical: fix only what the note points to. Keep verified facts, the
sources field, headings, section count and sentences that carry passing KPIs.
Prove no regression:

1. Before/after sentence for each change.
2. Re-run the score tool; untouched KPIs did not drop.
3. Judge dimensions that were >= 80 stay >= 80.
4. Diff shows only in-scope edits.

Touch only failing parts when looping; rewriting passing sections turns measured
progress into noise.

## 4. Revision note on delivery

Each delivered revision carries a 250-500 character note: what changed, how,
and why (cite judge items or editor notes). Example: "Opening now answers the
fee question in the first sentence (judge AEO item 2). FAQ 3 shortened to 52
words. Sources and headings untouched; score re-run shows no KPI drop."

## 5. Measure after publishing (+14 / +28 days)

Publishing is a human action. When it happens, record dates on the item:

| When | Check |
|---|---|
| Publish day | New pages: at least 3 inbound internal links from live, indexed pages; request indexing |
| +14 days | Interim check: indexed? impressions appearing? any rendering or schema error? |
| +28 days after the settling period | Search-console comparison of the next 28 days against the preceding 28 days: clicks, impressions, CTR, position |

Use untouched siblings of the same type as control. Do not make further content
decisions on a page before the +28 comparison unless a defect is found. Low CTR
at position > 8: change title/meta only; leave a body whose opening already
answers the query.
