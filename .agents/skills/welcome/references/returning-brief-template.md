# Returning Brief Template

Format for `welcome` Path B (B3-B5) and the chat output. Omit empty sections;
never invent tasks.

## Evidence order

1. `state/context.toon` - compare saved HEAD SHA with `git rev-parse HEAD`; if
   different run `git diff --name-status <sha>..HEAD` and say "N commits not yet
   reviewed".
2. Latest `outputs/report-YYYY-MM-DD.toon` - proposals and `needs_review` items,
   labelled "open from last /welcome, status unknown".
3. Role files: open `- [ ]` in `TASKS.toon`, `PLAN.toon`, last ~10 dated `MEMORY.toon`
   entries, `RULES.toon`.
4. `.agents/skills/*/outputs/*` - plan files are task sources; a plan absent from
   `TASKS.toon`/`MEMORY.toon` is "not linked to TASKS yet".
5. `git status --porcelain` - uncommitted work summary.
6. Harness session logs (see `session-sources.md`), last 3 days, best effort.

## Chat template

```
Scope: <root> | Mode: returning (<reason>) | Role: <role|none>

## Git
<last 3 commits>  <uncommitted warning or "clean">

## Where we were
- Claude Code: <1-2 sentences: last exchange, unfinished list items>
- Codex: <...>   - Antigravity: <...>   (omit harnesses with no sessions)
- SHA drift: <N commits since last run>

## Open tasks
- [role TASKS] <item> - <evidence>
- [unlinked plan] <file> - not linked to TASKS yet
- [blocked] <item> - <who can unblock>

## Role fixes (max 5)
- <file> - <change> - <evidence>

## Next 3 tasks
1. What: <verb first>  Evidence: <file:line>  Done when: <check>  Risk: <low|med|high>
2. ...
3. ...

Resume first: <one sentence: most recent, least blocked, already half done>
```

## Example

```
Scope: /repo | Mode: returning (state/context.toon present) | Role: 02_backend

## Git
a1b2c3d fix: retry on timeout | working tree clean

## Where we were
- Claude Code: last session wired the retry helper; export test still red.
- SHA drift: 3 commits since last run.

## Open tasks
- [role TASKS] Fix export test - tests/test_export.py failing on main
- [unlinked plan] plan-implementation-...-retry.md - not linked to TASKS yet

## Role fixes
- TASKS.toon - ticked "add retry helper" - commit a1b2c3d

## Next 3 tasks
1. What: Fix failing export test. Evidence: tests/test_export.py:42. Done when: pytest passes. Risk: low.
```

## Empty-state rule

If nothing is open (clean tree, no tasks, no unlinked plans), say so explicitly
and derive three tasks from role backlogs, `git log -5 --stat` gaps and unused
skills. Ask the user which to start; never start unasked.
