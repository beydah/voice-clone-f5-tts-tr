---
name: workspace-structure
description: Inventory or reorganize an existing multi-repository workspace while preserving file ownership, private records, and Git boundaries.
---

# Workspace structure

1. Run `scripts/workspace_inventory.py --root TARGET --json`; inspect the actual
   roots, manifests, framework entrypoints and dirty files before proposing moves.
2. Read [organization rules](references/organization.md). Build a source → target
   manifest with a reason, content hash for approved non-secret files, and Git owner.
3. Keep user-fixed names and framework-required files in place. Move only approved
   artifacts; update references in the same change and independently read back hashes.
4. Use `scripts/privacy_guard_audit.py --root TARGET --json` to check tracking and
   ignore boundaries without inspecting secret contents. Preserve .env.example.
5. Verify root names, HEAD/index state, untouched dirty files and relevant checks.
   Report moves/deletes separately from edits, including anything deliberately retained.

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

Read [private backup workflow](references/private-backups.md) when explicitly implementing encrypted backup/restore. Never generate identities or back up private content as an ordinary inventory side effect.

Read [workspace inventory](references/workspace-inventory.md) for a read-only directory map or resource inventory without opening private contents.
