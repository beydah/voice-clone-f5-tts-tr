---
name: web-project-audit
description: Audit a specified website for navigation, responsive UX, search metadata, content quality, or public WordPress access without live writes.
---

# Web project audit

Read [site and search checks](references/site-search.md) or
[WordPress access](references/wordpress.md), as the task requires.

1. Inspect the target's source/runtime and choose a small task-relevant page set.
2. `scripts/site-audit/page_probe.py --root TARGET --json` performs no network request.
   Supply `--url https://...` explicitly for a read-only single-page metadata probe.
3. For visual claims, inspect current rendered screenshots in desktop/mobile and
   exercise the relevant flow with the available browser. Record inaccessible checks.
4. Tie findings to an observed URL/state, severity, reproduction and expected behavior;
   separate confirmed defects from hypotheses and manual-review items.
5. Propose or implement only authorized fixes. A successful crawl does not authorize
   credential use, WordPress edits, tracking, email, deploys or indexing private content.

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
