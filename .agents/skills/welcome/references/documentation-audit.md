# Scoped documentation and agent-reference audit

## Select documents before reading

Start with canonical public entrypoints and documents affected by the task. Exclude dependency/build trees, private notes, secrets, global agent archives, and unrelated historical outputs. Expand only when a discovered reference requires it. A repository-wide audit is appropriate when requested; ordinary welcome orientation stays targeted.

## Link checks

1. Extract real Markdown links and reference-link definitions. Inline-code strings can be examples rather than file references; inspect their context before classifying them.
2. Resolve relative links against the **containing document's directory**, not automatically the repository root. URL-decode local paths and separate query/fragment components.
3. HTTP(S), email, telephone and same-document anchors are not local-file checks. Root-relative web routes and generated API pages may be valid without a matching disk file. Check them using project routing conventions; do not rewrite them as file paths.
4. A path that escapes the authorized root is `outside_scope`, not proof of a defect. Ask for expanded scope only if verifying it is necessary.
5. For missing paths, use scoped filename or reference searches. A unique basename match is a candidate, not proof: inspect the target's purpose and the link text. Zero or ambiguous matches remain `needs_review`.
6. Change a link only when the intended destination is supported by evidence and documentation editing is authorized. Preserve fragments only when the target supports them. Rerun the focused link check after edits.

The bundled helper checks explicitly passed Markdown files, relative inline links, reference links and local file existence. It skips code examples and external/site-root links. Complex nested Markdown, HTML links and heading anchors require a manual or repository-native check. It never searches replacement files or rewrites a document.

## Factual synchronization

Cross-check a claim against an inspected source of truth:

| Claim | Evidence |
| --- | --- |
| Runtime/version | Manifest, lockfile or configured runtime |
| Validation command | Package script, test configuration or CI job |
| Route/module/file count | Scoped inventory with exclusions stated |
| Tool capability | Existing entrypoint and its actual `--help` |
| Completion or deployment | Current test/run or independently observed live result |

A script named `test` is not evidence that its tests pass. A commit is not evidence of production behavior. Record the date and scope for observations that can drift.

Allowed factual corrections stay within the task: stale paths, renamed entrypoints, provably incorrect commands and measured counts. Keep product decisions, requirements, unresolved questions and historical records intact. When instructions conflict or a requirement's owner is unclear, report the exact conflict as `needs_review` instead of resolving it by preference.

## Report or edit log

For each finding record document/line, claim or link, inspected evidence, verdict, and proposed or applied change. Use `confirmed`, `needs_review`, `outside_scope` or `not_checked` precisely. If fixing authorized documents, log the actual before/after and rationale in the report; do not create an auxiliary log when none is useful.
