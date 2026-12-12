# Safe Git workflow

- Inspect the correct repository root and `git status --short` before proposing a change. Nested product repositories are independent.
- Preserve the user's existing changes; review named paths and diffs before any requested staging.
- Never use `git add -A`, destructive reset/clean, or force push. Do not initialize, stage, commit, push, publish, or change remotes unless the user explicitly requested that exact action.
- When authorization covers a mutation, report the exact paths and inspect status again afterward.
