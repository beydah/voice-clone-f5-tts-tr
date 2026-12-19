# Implementation Plan Template

Full template for the single plan file `plan-loop` writes in Stage 6. File name:
`.agents/skills/plan-loop/outputs/plan-implementation-YYYY-MM-DD-<topic>.toon`.
Plain markdown; no harness plan mode.

## Writing rules

- One file per task; if the scope changes after approval, add a dated "Change Log" section instead of a new file.
- Every proposed change names a file path and a verification step.
- Group changes by component, not by the order you thought of them.
- Mark each item with an owner tier (`haiku`/`sonnet`/`opus` or the harness equivalent) when delegation is planned.
- Anything unverified goes to Open Notes, never into a confident sentence.
- No secrets, tokens or personal data.

## Template

```markdown
# <Task title>

## Role
<$ROLE> - <one-sentence reason>

## Role Doc Updates
| File | Change | Reason |
|------|--------|--------|

## Research Summary
1. <angle>: <finding> -> <impact>
(5 lines)

## Prepared Tooling
### Skills
| # | Name | Status | Reason |
### Tools
| # | Name | Status | Reason |
### Tests
| # | Name | Status | Reason |

## User Decisions
| Question | Answer |
|----------|--------|
| Scope | |
| Design | |
| Priority | |
| Risk / rollback | |
| Definition of done | |

## Proposed Changes
### <Component A>
- `path/to/file` - what changes and why (owner tier, scope)
### <Component B>
...

## Delegation
| Agent | Model tier | Scope (files) | Forbidden paths | Done criterion |

## Verification Plan
- Command: `<test or lint command>` expected: <result>
- Live smoke test (only when an external path is added or changed): one real
  call per path, expected output, failure behaviour.

## Rollback
<how to undo: revert commit, restore file, flag off>

## Open Notes
- needs verification: ...
- non-conforming existing names: ...
```

## Worked example (shortened)

```markdown
# Add retry with backoff to the export job

## Role
01_product-manager - the task is a backlog item with user-visible impact.

## Role Doc Updates
| File | Change | Reason |
|------|--------|--------|
| TASKS.toon | closed 2 stale items | already merged |

## Research Summary
1. Topic: exponential backoff with jitter is the documented default -> use it.
2. Alternatives: a queue library exists but adds a dependency -> rejected.
3. Implementation: most examples cap retries at 5 -> adopt.
4. Pitfalls: retrying non-idempotent calls duplicates data -> guard writes.
5. Validation: assert call count with a fake clock -> test design.

## User Decisions
| Question | Answer |
|----------|--------|
| Scope | export job only |
| Design | in-code helper, no new dependency |
| Priority | before the next release |
| Risk / rollback | revert one commit |
| Definition of done | new tests green, one real export succeeds |

## Proposed Changes
### Export job
- `src/export/job.py` - wrap upload in `retry()` (sonnet, scope: src/export/)
- `src/util/retry.py` - new helper (haiku, scope: src/util/)

## Verification Plan
- `pytest tests/test_retry.py` expected: all pass
- Live smoke test: run one export against staging; expected: file present; on failure: error logged, exit code 1

## Rollback
Revert the single commit.

## Open Notes
- needs verification: staging rate limit
```
