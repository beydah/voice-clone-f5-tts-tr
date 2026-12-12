---
name: agent-surface
description: Create or repair repository agent roles, skills, Python tools, and their isolated contract tests.
---

# Agent surface maintenance

Use this for the repository's agent system, not as an application test framework.
Read [contracts](references/contracts.md) and [proof cases](references/proof.md).

1. Inspect existing local roles/skills/tools/tests and their actual consumers.
2. Run `scripts/role_contract_audit.py --root TARGET --json` and
   `scripts/tools_audit.py --root TARGET --json`; treat an empty expected surface
   as missing, not successful. Do not fabricate role activity or historical memory.
3. Preserve existing stable role IDs and append-only memory. Make RULES.md the
   owner of durable role rules; keep AGENT.md a short routing contract.
4. Give each skill a narrow name/description and load-on-demand references. Keep
   tools deterministic and read-only by default with compact JSON and explicit roots.
5. Write meaningful failing fixture tests, fix the contract, then run the real
   local checks. Do not assert application behavior through agent structure tests.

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

Read [role maintenance](references/role-maintenance.md) when validating or tidying role contracts (AGENT/RULES/KNOWLEDGE/MEMORY/TASKS).
