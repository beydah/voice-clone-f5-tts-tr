---
name: welcome
description: Orient to a repository, identify its current state and propose grounded next steps. Also resume from project-local continuity evidence with $welcome continue or a request to continue prior work.
---

# Welcome — repository orientation and continuity

Choose one mode before exploring:

- **Orientation:** `$welcome` or `$welcome <role>` prepares a concise, evidence-based view of the current repository.
- **Continue:** `$welcome continue` or a clear request to resume uses [continuity](references/continuity.md). It is read-only and does not repeat the full orientation.

For resume behavior, use [continuity mode](references/continuity.md). Optional local helpers are in `scripts/continuity/`; they are not required for a useful handoff.

Follow the nearest `AGENTS.md` and `README.md`. At a nested repository, use that repository's own instructions and Git root; do not silently analyze its parent workspace.

## Orientation

1. **Set scope.** Resolve the current directory and nearest repository/workspace root. Read its `AGENTS.md` and `README.md`; inspect project-specific instructions only when the task points to that project.
2. **Establish read-only state.** Check Git status and the latest three commits when Git exists. If it does not, report that fact; never initialize Git, create a baseline commit, stage, commit or stash changes.
3. **Understand the project.** Identify the stack and purpose from manifests and entrypoints. Read a small set of relevant docs and inspect only files needed to explain the current state. Skip dependency, build, cache, generated and private directories.
4. **Review agent guidance.** Check the applicable `AGENTS.md`, local `.agents/` skills/tools/roles, and referenced paths. Treat other providers' files as context only; Codex follows the active `AGENTS.md` chain.
5. **Select a role only if the project defines one.** Match a requested role to existing role guidance. Do not invent roles, history or permissions. Ask when the requested role is ambiguous.
6. **Report up to three grounded next steps.** Include the evidence, a concrete completion signal and material risk for each. Mark uncertain observations as needing review.

Orientation is read-only. Report broken links, outdated facts and possible documentation improvements; edit only when the user asked for those edits or included them in the authorized task. Do not run tests, network audits or production checks unless requested.

## Continuity mode

Follow [continuity](references/continuity.md). Prefer the current conversation, project-local handoffs, role task lists, relevant skill outputs and scoped Git evidence. Do not search stored agent transcripts or private memory by default. Keep the report read-only; save a handoff only when the user requests it.

## Privacy and output

Discover paths and metadata before reading content. Read health, financial, journal, client or other private material only when the authorized task specifically needs it; never read secrets. Do not copy task history, transcripts, credentials or company records into the repository. Return findings in chat unless the user asks for a persistent report; then use the target's documented ignored output location.

## Self workspace behavior

When the target is the Self workspace, treat it as a personal workspace rather than one product repository. Read root `AGENTS.md` first. Analyze only the named product repository under `03_Product/`; never scan all product repositories by default. Preserve its ten Brain areas, keep private records local, never read `01_Brain/secrets/`, and keep generated reports under the producing skill's ignored `outputs/` or `state/` directory.
