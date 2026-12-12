# Repository orientation

## Establish the active scope

The requested directory is the scope boundary. Read applicable ancestor instructions and the nearest project instructions, then the relevant `README.md`. A workspace containing several repositories is not one repository: inventory their root metadata, then inspect only the repositories named by the task. Avoid dependency, build, archive, generated output, and private record trees.

Repository-local guidance and the user's role choice override this generic workflow. If a local copy of this skill is the file already being read, continue here rather than recursively reopening itself.

## Git baseline

Use read-only commands in the active target:

```text
git -C <target> rev-parse --show-toplevel
git -C <target> status --porcelain=v1
git -C <target> log -3 --format="%h %ad %s" --date=iso-strict
git -C <target> rev-parse HEAD
```

Record the repository root, HEAD, branch, changed paths and recent areas of work. Git history proves recorded changes, not deployed behavior or successful tests. A dirty tree belongs to the user until authorship is established; do not stash, stage, commit, reset, clean, or claim those edits. An unborn branch has no HEAD yet and is still a usable repository. If Git is unavailable or absent, continue with filesystem evidence and state the limitation; do not create a baseline commit.

The optional `scripts/repo_context.py` helper collects these observations without writes. Pass only explicitly scoped Markdown documents with repeated `--doc` arguments. A missing link makes its JSON `status` `needs_review` and its exit code 1; invalid input returns `fail` and exit code 2. A non-Git directory is reported normally. The helper does not parse every Markdown construct, verify anchors, discover replacements, or inspect factual claims; use the documentation reference for those decisions.

## Identify the project from evidence

| Evidence | Inspect for |
| --- | --- |
| `package.json`, lockfile | Framework, scripts, runtime and package manager |
| `pyproject.toml`, `requirements.txt` | Python package boundaries, supported version, tests |
| `go.mod`, `Cargo.toml` | Module/crate roots and native validation |
| `composer.json`, `Gemfile` | Server framework and existing test commands |
| CI configuration | Checks actually required by this repository |
| Route/source/test metadata | Main entrypoints and high-level surface size |

Multiple manifests indicate modules to investigate, not permission for a recursive full scan. Label counts with their scope and exclusion rules. Read targeted source only where it resolves project identity, a documented claim, or a concrete recommendation. Do not inspect `.env` values or account credentials to infer a framework.

## Documentation and agent configuration

Read relevant `README`, contributor guidance, architecture notes and linked entrypoints. Use [documentation audit](documentation-audit.md) for link and fact checks.

Inspect available role/skill descriptions and relevant tools without reading every role memory or historical report. Check whether referenced entrypoints exist, conflicting guidance has a clear precedence, and described tools have real CLI help. Do not promise capabilities from tools that are absent. A repository without `.agents/` needs no scaffolding merely for onboarding.

## Resolve the role by intent

Observe the project before narrowing the analysis to a persona. A user-specified role takes priority. Otherwise use the repository's intent-to-role rules and read only the relevant role contract. If the repository has no roles, describe the requested operational perspective without creating one. Ask only when a remaining role ambiguity changes decisions or access.

State the active perspective, decisions covered by the task, and actual write boundaries. A persona does not grant additional permissions.

## Deliver useful recommendations

Normally aim for up to three codebase priorities and up to three agent-configuration priorities, using only supported findings. Preserve a count explicitly requested by the user; if evidence supports fewer actionable items, label the uncovered slots instead of inventing defects.

| Action | Evidence | Done criterion | Risk |
| --- | --- | --- | --- |
| Repair a stale test command | Inspected README line and actual package script | Documented command runs the intended suite | Low; documentation-only |

Distinguish recommendations from accepted tasks. Do not begin unrelated fixes simply because onboarding found them. End with one concrete next action tied to the user's goal.

## Optional continuity artifacts

If a saved handoff is requested or already part of the authorized repository workflow, use its existing destination. A generic fallback is the target repository's `.agents/skills/welcome/outputs/`:

- `context.md`: date/timezone, target root, repository identity, HEAD/branch, dirty-tree summary, active goal and exact task/plan paths.
- `report-YYYY-MM-DD.md`: findings, evidence, recommendations, limitations and `needs_review` items.
- `docs-changes.md`: factual edits actually made, with file/line, before/after and rationale.

Preserve existing history; append a dated run or create a distinct topic filename. Keep private outputs local according to repository policy. These are runtime artifacts, never installed skill resources.
