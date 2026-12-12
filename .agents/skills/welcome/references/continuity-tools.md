---
name: session-continuity
description: Start, resume, summarize, plan, or hand off repository work using current Git evidence and local task records.
---

# Session continuity

Choose the relevant mode in [session modes](references/modes.md). Do not execute
every mode for a simple status request.

1. Resolve the target, read its instructions and inspect current Git status/HEAD.
2. Use `scripts/daily_git_activity.py --root TARGET --date YYYY-MM-DD --json` only
   when commit activity answers the task. An unborn repository is valid context.
3. Read the target's relevant TASKS/approved plan/handoff records. Do not scan global
   conversation stores or unrelated repositories to infer missing history.
4. Separate verified results, unverified proposals and decisions still needed.
5. Save a target-owned handoff only if requested/authorized; otherwise respond in chat.
   Report commits, pushes or deploys only from fresh evidence of those operations.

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
