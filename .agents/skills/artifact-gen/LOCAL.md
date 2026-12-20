# artifact-gen - local guidance

Use the nearest AGENTS.md. No additional project overrides.

## Folded skill: knowledge-artifacts (2026-12-20)

Former repo-local skill `knowledge-artifacts`, merged into `artifact-gen` in the skill kit v3 sync. Its rules apply whenever this skill runs on that topic. Original description: Turn authorized notes and source material into structured summaries, documents, learning content, standalone HTML artifacts, or private reflections and journal drafts.

# Knowledge artifacts

Select [notes and documents](references/knowledge.md), [HTML, diagrams and learning](references/artifacts.md), or the private [personal reflection mode](references/personal-reflection.md) for the requested output.
The [standalone HTML template](templates/standalone.html) is offline and unbranded.

1. Identify audience, authorized input and the output's canonical owner.
2. Preserve originals; distinguish source facts, explicit decisions, actions and
   inference. Missing owners/dates are marked missing, never invented.
3. Use available document/spreadsheet/presentation tools for those formats. If they
   are unavailable, state the limitation and offer an honestly labelled text draft.
4. For HTML, run `scripts/artifact_check.py --root TARGET --input RELATIVE.html --json`.
   This is static evidence only; rendering, keyboard and overflow checks remain separate.
5. Keep private source notes and generated state local according to target rules.
   Mail drafting, artifact publication and sending are distinct actions.

#### Target and authority

Use the caller's current repository or explicit `--root PATH`. Read its nearest
AGENTS.md before taking action; a workspace instruction never replaces a product
repository's own rules. Preserve independent Git roots and pre-existing changes.
Read only relevant references. Do not read credentials, private records or agent
session stores to guess context. A workflow does not authorize commits, pushes,
mail, deployments, live writes or irreversible cleanup. Apply the user's actual
task authorization; do not request it again merely because this guide mentions it.

#### Output location

Keep installed skill files immutable during ordinary use. Write only to the
target repository's documented report/state location when that write is part of
the task; otherwise return a concise report in chat. Never default output to this
installed directory or another repository. No network is needed by default.

### knowledge-artifacts: references/artifacts.md

#### Offline artifacts, diagrams and learning

Start with a useful content hierarchy and readable typography. Use native inline
SVG for diagrams, labelled nodes/connectors, a legend where relationships are not
obvious, and a text alternative. Pick flowchart for decisions, sequence for calls,
ER for data relationships, timeline for dates, swimlanes for ownership. Prefer
Mermaid when a compact engineering diagram already communicates the result.

Standalone HTML uses inline CSS/JS, semantic headings, labels and keyboard-reachable
controls. No CDN fonts, embedded private data or automatic external requests. Use
responsive layouts, reduced-motion preferences and print CSS. Keep editable source
alongside exports and independently inspect a rendered export before claiming fidelity.

Learning content states objectives and explains why answers are correct; distinguish
source evidence from invented examples. Label synthetic examples and validate them.
Use plausible distractors for quizzes and clear feedback; do not copy a private lesson
bank or preserve company names as default teaching content.

An artifact build verifies static structure, renders the actual output, checks its
primary interaction and then publishes only when requested. A static HTML audit does
not prove browser behavior, accessibility compliance or publication success.

### knowledge-artifacts: references/knowledge.md

#### Notes, meetings and documents

Organize a multi-file piece of work together; keep simple single-file notes flat.
Use the workspace's documented notes/docs/meets/learns/assets owners, not a copied
organization path. Customer files belong to their own local client boundary.

Meeting summaries distinguish facts, decisions, unresolved questions and actions.
Each action records only a known owner and due date; label inferred interpretations.
Do not transfer raw transcripts into global skills or use another client's examples.

Keep raw originals unchanged and document significant edits. For financial/health
or secret-adjacent material, restrict reading/output to the explicit task and the
local privacy boundary. Do not automatically index personal notes or global logs.

Client-status mail templates take recipients, timeframe and evidence explicitly.
Produce drafts by default; sending requires authorization for that communication.
No corporate addresses, sample customers or default service credentials are bundled.

### knowledge-artifacts: references/personal-journal.md

---
name: personal-journal
description: Guides capturing daily reflections, learnings, priorities, and personal retrospectives into 01_Brain/notes/journals while honoring privacy standards.
---

#### Personal Journal Skill

Provides structured formatting and habits for personal note-taking, daily summaries, and retrospectives in `D:\Self\01_Brain\notes\journals`.

##### Applicable Assistants
- Google Antigravity, Claude Code, OpenAI Codex, and any CLI-based agent.

##### Core Rules
1. **Directory Structure**: Store entries under `01_Brain/notes/journals/YYYY/MM/` or directly in `01_Brain/notes/journals/` using date-based naming (`YYYY-MM-DD.md`).
2. **Template Structure**:
   - Focus / High Point of the Day
   - Work & Project Progress (cross-referencing products)
   - Personal Health & Well-being
   - Key Learnings & Adjustments for Tomorrow
3. **Local Exclusivity**: Ensure journal files stay local and are never committed to remote repositories.

### knowledge-artifacts: references/personal-reflection.md

#### Personal reflection and journal mode

Use this mode only when the user asks to capture a reflection, daily note, learning, priority review, or retrospective. In Self, the canonical location is `01_Brain/notes/journals/`; read that folder guide before writing. Follow the user’s date and naming conventions and keep private entries local and ignored.

Use only information authorized in the current request or conversation. Keep sensitive health, finance, relationship, or client details out unless specifically needed. Do not infer missing dates, priorities, feelings, or outcomes. Preserve source notes and distinguish direct reflection from assistant-generated summaries. Return a draft in chat unless the user asks to save it at a documented destination.

A useful optional structure is: focus or high point; work and project progress; personal wellbeing only if volunteered; learning; next adjustment. Omit sections that do not fit the user’s note.
