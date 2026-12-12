# Rules and Docs Sweep

Procedure for `goodbye` Step 1 over agent rule files and project docs. Budget:
about 15 files, targeted reads, never a walk over all of `docs/**`.

## Scan list

| Source | Scope |
| --- | --- |
| `AGENT.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.claude/CLAUDE.md` | agent rules |
| `.agents/**/*.md` (roles, tool READMEs; not logs) | agent-specific docs |
| `docs/**/*.md` | project docs, only files touched or implied by this session |
| `README.md`, `CHANGELOG.md` | entry points; changelog is dated history |

Absent structure means the project does not use it: skip silently, never invent.

## Three questions per file

1. **Stale or wrong?** Does it contradict something that changed this session: a
   deleted tool still referenced, a changed command, path or API in old form, a
   finished TODO still open. Evidence must be code or git state.
2. **Contradiction?** Do two files state conflicting rules on one topic? If it
   is unclear which is right, do not fix: report `needs_review` and ask.
3. **Missing and important?** A gotcha, a "why we did it this way", a new
   tool/skill/rule not written anywhere. Add to an existing suitable file.

## Allowed and forbidden

| Allowed | Forbidden |
| --- | --- |
| Verifiable factual correction (version, count, path, command) | Deleting sections or rewriting files |
| Rewriting a dead path when exactly one file has that basename | Reinterpreting decisions or requirements |
| Appending a missing rule or gotcha | Writing an open decision as closed |
| Marking a done TODO with evidence | Adding secrets or environment values |

## New rule capture

When the user stated a rule during the session ("always do X"), append it to the
relevant rules file as a bullet and follow it. If it was said three times in
different sessions, promote it: add it to a rules file or to a skill.

## Reporting

Each edit: `file:line - before -> after - reason`. Counts at the end: fixed N,
left open M, `needs_review` K. No separate log file.
