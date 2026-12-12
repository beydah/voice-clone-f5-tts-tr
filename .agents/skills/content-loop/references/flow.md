# Flow: writer-judge content loop

Goal: bring a CMS item to publish-ready quality for **SEO / GEO / AEO / FISHING /
TRUST**. Rules come from [quality-rules.md](quality-rules.md); this flow measures
them and loops until the threshold. No publishing: the result is handed to a
human editor in the `<delivery status>` named in LOCAL.md.

## Roles

| Role | Job | Writes files? |
|---|---|---|
| **Coordinator** | Runs the flow: fetches sources, starts agents, collects scores, requests revisions, verifies delivery, reports. | Shared files only (index, report, rules) |
| **Keyword agent** | Plans key1-key5 before writing, one-line reason each. | Its brief only |
| **Writer agent** | One per item. Writes only its own draft file. Runs the score tool and clears errors before the judge sees it. | Its draft only |
| **Judge agent** | Scores the rubric, returns concrete revisions. Never edits text. Different model from the writer. | None |

## Done criterion (both required)

1. `<score command>` -> `errors: []` and automatic KPI >= 80%.
2. Judge rubric: **each** of the five dimensions >= 80.

Rounds: default max **3** revision rounds (LOCAL.md may set e.g. min 2 / max 5).
Stop and report instead of forcing the threshold when:
- total score rose by less than 2 points in a round (stagnation);
- scores rise while the text loses naturalness for a human reader (text shaped
  to the rubric);
- the judge's score oscillates around the threshold (judge noise is about +-6):
  ask the user.

Never lower a threshold to pass. An item that does not pass is reported as
`needs_review` with what could not be solved and why.

## Judging

The judge scores five dimensions (SEO, GEO, AEO, FISHING, TRUST), each 0-100, using
[judge-rubric.md](judge-rubric.md): dimension definitions, JSON output, caps, scoring
anchors and examples. The writer receives textual revisions, not numeric scores.

## Steps

### 1. Prepare (source + notes)
```bash
<fetch command> --id <ID>        # writes <draft folder>/<type>/<ID>...
```
Read the raw source, open editor notes and, if needed, current official sources.
Look at 2-3 siblings of the same type. For revisions of a published item, start
from the **live record** (drafts and live can drift). If the fetch reports the
source changed, is empty, shrank suspiciously or redirected, stop and follow
LOCAL.md (usually: ask the user).

Brief inputs (keyword plan, SERP note, search-console queries, entity proof, sources):
see [brief-template.md](brief-template.md).

### 2. Write
The writer fills title, body, meta description, keywords, FAQ and JSON-LD
fields with quality-rules. It writes only its own file.

### 3. Measure
```bash
<score command> --draft <file>
```
The writer clears all errors first. Warnings do not block; each is read and
either fixed or kept with a one-line reason. Then the coordinator gives the judge
the draft, the source, the rubric and the score output.

### 4. Revise
The coordinator forwards failing KPIs, warnings and the judge's revisions for
dimensions below 80. Touch only failing parts; do not rewrite sections that
already pass (that turns measured progress into noise and risks regressions).
Back to step 3.

### 5. Deliver
```bash
<deliver command> --draft <file> [--revision-note "..."]
```
The tool re-checks the threshold, writes the `<delivery status>` and reads the
record back. Revisions carry a 250-500 character note: what changed, how, why
(citing judge items). The coordinator reports a per-round score table. The draft
stays in `<draft folder>`.

### 6. Measure after publishing (optional)

See [revision-playbook.md](revision-playbook.md) (publish + 14 / +28 day measurement).

## Revision mode (editor notes)

Text-or-sync diagnosis, surgical edits, no-regression proof and the note-response
table: see [revision-playbook.md](revision-playbook.md). Read it before touching any
published item or answering editor notes.

## Judge calibration

The judge reads recent editor notes or the local lessons table (about the last
20) as examples and penalises the errors they point to. Typical: wrong reader,
panic or generic title, source parentheses, summary repeated in FAQ, forced FAQ,
same meta pattern across siblings.

## Agent budget and file scope

- 5-10 sub-agents per batch; for small rounds (<= 3 items) 1 writer + 1-2 judges.
- Order: keyword agent -> writers -> judge.
- Each agent is told exactly which files it may write; scopes never overlap.
- Shared files (rules, index, report) are written only by the coordinator.
- The judge writes nothing; it answers in its final message.
- Scratch scripts too: each agent uses its own sub-folder `<role>_<ids>/` in the
  scratch area; no shared generic names like `build.py`.
- On Windows, write non-ASCII content with a file-write tool or Python
  `encoding="utf-8"`, not shell heredocs; set `PYTHONIOENCODING=utf-8` when
  printing. Corrupted encoding sent over REST becomes corrupted live text.

## Coordinator verification

An agent report is not evidence. Before delivery the coordinator:
- runs `<score command>` itself and reads the output;
- checks the draft really changed (diff) and only in-scope files were written;
- after delivery, reads the record back and confirms status and content;
- if its own measurement contradicts the agent's report, its measurement wins.

## Lessons

- **Few rules, natural text.** Turning every note into a hard rule makes text
  robotic (forced links, filler, invented facts).
- **The tool is the front gate; the judge decides done.** 100% automatic KPI can
  still score low with the judge.
- **Verify sources.** A search-engine snippet is not a source; critical facts
  (closure, date, reason) are seen on the source page first.
- **A keyword can force invention.** If a keyword needs a claim the source lacks,
  change the keyword, not the sentence.
- **Sibling drift.** Pages written in the same round converge; give each writer
  a different angle.
- **Rules apply to body + FAQ + JSON-LD together.**
- **Take the writer's "the tool is wrong" seriously;** if a KPI cannot pass
  without damaging the text, suspect the tool first.
- **No content decisions before the app/template change is live.**
- **Low CTR at position > 8:** change only title/meta first; leave a body whose
  opening already answers the query.
- **Some SEO plugins do not recompute scores on REST writes;** open the item in
  the editor and save once to persist them (see LOCAL.md).

## Prohibitions

- No publishing; delivery only to `<delivery status>`.
- No fact absent from the source or a named official source.
- No two agents writing the same file.
