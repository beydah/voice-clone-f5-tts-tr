---
name: knowledge-artifacts
description: Turn authorized notes and source material into structured summaries, documents, learning content, standalone HTML artifacts, or private reflections and journal drafts.
---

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

## Target and authority

Use the caller's current repository or explicit `--root PATH`. Read its nearest
AGENTS.md before taking action; a workspace instruction never replaces a product
repository's own rules. Preserve independent Git roots and pre-existing changes.
Read only relevant references. Do not read credentials, private records or agent
session stores to guess context. A workflow does not authorize commits, pushes,
mail, deployments, live writes or irreversible cleanup. Apply the user's actual
task authorization; do not request it again merely because this guide mentions it.

## Output location

Keep installed skill files immutable during ordinary use. Write only to the
target repository's documented report/state location when that write is part of
the task; otherwise return a concise report in chat. Never default output to this
installed directory or another repository. No network is needed by default.
