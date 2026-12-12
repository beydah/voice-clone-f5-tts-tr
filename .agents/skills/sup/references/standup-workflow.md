# Daily evidence and prioritization

## Scope and dates

Use the user's date/timezone, otherwise the active environment. Yesterday means the previous local calendar day, not the last 24 hours. State the actual date range. Inspect only requested repositories or projects necessary for the current task; a workspace parent does not combine nested Git histories.

If yesterday has no records, say so. You may use the most recent active date after a bounded relevant history lookup, but label that date explicitly. If there is no useful activity history, return `no records found` instead of inventing yesterday's work.

## Sources and evidence limits

1. Current conversation: user decisions, research, verified work and live actions actually observed here.
2. Relevant task/plan record: accepted open work and recorded evidence, with dates.
3. Read-only Git log for the date window and current working tree.
4. Targeted code/diff inspection where a commit title is ambiguous.

Example command shape, using timezone-aware timestamps appropriate to the user's calendar day:

```text
git -C <repository> log --since=<yesterday-start> --until=<today-start> --format="%h %aI %s" --shortstat
git -C <repository> status --porcelain=v1
git -C <repository> show --stat <relevant-commit>
```

Check relevant boundary timestamps if exact midnight activity matters. Commit timestamps and messages describe recorded history; they may not identify when a feature was deployed or who authored a current dirty file. A non-Git directory or unborn repository is a valid limited-evidence state. Never initialize Git for a stand-up.

Read an existing activity helper's `--help` before using it; no named helper is assumed to exist. Do not search global agent stores for uncommitted research. Use this conversation or explicitly supplied continuity paths. If production evidence is already available in authorized context, include its observation time. Contact a live site only if the user requested that check or already authorized it in the task.

## What changed yesterday

Describe actual behavior and its value rather than copying commit messages or counting files. Group multiple commits for one outcome. Prefer user-visible behavior, data correctness, incident recovery, performance and delivered content over formatting or renames. Documentation or infrastructure can be major when its concrete outcome warrants it.

Label the evidence level:

- `verified`: an actual check/render/read-back observed at the stated time.
- `recorded change`: code/history establishes the modification; runtime result is unverified.
- `in progress`: observed current work with no completed acceptance evidence.

Do not put unfinished work in a completed table without that qualification. Do not claim business impact that was never measured; use a concrete functional outcome instead.

## What should happen today

Every proposed action needs `why now`: it completes accepted work, removes a blocker, verifies an unproven result, or addresses a demonstrated issue. Include a done criterion and dependency where relevant. Old recommendations are suggestions, not accepted tasks; label them accordingly. Prefer finishing the supplied work before introducing a separate backlog.

Useful row selection is normally up to five major items per table. If the user explicitly requested five, keep five numbered slots; unsupported slots say `no further evidence-backed item` and do not become tasks. Without a fixed requested count, return fewer rows and state the actual count. Do not run tests solely to fill a table; quote prior check time/scope, or identify the next focused check as today's action.

## Output contract

Keep the output brief. A concise evidence-first layout is:

| Yesterday: change | Evidence | Outcome / verification |
| --- | --- | --- |
| Actual outcome | Commit, task path or session event | Measured result or stated limit |

| Today: action | Why now / dependency | Done criterion |
| --- | --- | --- |
| Concrete next step | Accepted task or observed blocker | Observable completion evidence |

If the user wants the original richer format, use `When / What / Why / How / Net Value` and include a compact evidence reference in `How`. Yesterday's net value is observed; today's is an expectation. Add at most a few lines for dates, material evidence gaps and the first suggested action. This routine does not commit, push, email or save a report automatically.
