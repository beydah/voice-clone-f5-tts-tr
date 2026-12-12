# Factual closure and handoff

## Establish the actual outcome

Review the current conversation's requested deliverables, accepted decisions, changed paths and verification. Use scoped read-only Git status/diff where relevant. Do not scan global agent histories, unrelated private records or all documentation to reconstruct a session that is already in context.

Check each deliverable against its acceptance evidence. A source edit proves a change exists; a passing test proves its tested contract; a screenshot proves a rendered state; independent read-back establishes an external write's observed result. Record scope and time where results can drift. A successful build does not establish mobile interaction or production state.

Do not end early with a wrap-up when necessary authorized work is still feasible. If the user explicitly stops the task, preserve its unfinished state and report it accurately. Do not call unassigned or unverified work delegated or complete.

## Check affected documentation

Inspect the small set of public instructions/docs whose claims changed during the session. Look for stale paths, contradictory commands, counts no longer matching a scoped inventory, and missing rationale needed to use the delivered feature.

Correct provable facts when documentation edits are within scope. Preserve historical dated records, product decisions, requirements and unresolved choices. Conflicting sources without an authoritative answer are `needs_review`, not an opportunity to reinterpret the contract. Do not append to assistant memory, role memory, task lists or knowledge banks just because the session ended.

Run relevant existing checks when the final changes still need verification. Reuse fresh results when no later change invalidated them. Do not run a full suite solely for ritual closure, and do not claim a planned or skipped check passed. Give the exact failed/unrun check and its practical limit.

## Optional continuity record

When saving a handoff is requested or part of the authorized repository workflow, use its existing record. Otherwise a local target output area such as `.agents/skills/goodbye/outputs/context-YYYY-MM-DD-topic.md` is a fallback, not an automatic write.

```markdown
Date/timezone and target repository:
User goal and accepted scope:
Current HEAD/branch, if available:
Completed outcomes and evidence:
Changed paths and unrelated user edits to preserve:
Checks run, results and limits:
Accepted open work / blocker / needed decision:
Relevant plan and task paths:
Smallest useful continuation:
```

Keep repository identities distinct and preserve existing same-day history by appending a dated run or selecting a distinct filename. Do not copy secrets, private payloads, account bindings or transcripts into the record. Updating persistent assistant or role memory needs an explicit request and must follow its dedicated destination rules; a general handoff request does not silently authorize every memory store.

## Optional recommendations

Offer these only when requested or useful to the actual closure; never make them a prerequisite for completing supplied work:

- **Unused skills:** inspect the current runtime inventory and select genuinely available, uninvoked capabilities relevant to a concrete session moment. State the name, when it would help and how to invoke it. A missing tool is not a recommendation that can run now.
- **Prompt/context tips:** observation from a specific exchange, practical effect, and an example improved prompt. Preserve the user's actual preferences.
- **Next tasks:** actual unfinished accepted work or optional suggestions with evidence, done criterion and reason to act next. Recommendations remain suggestions until accepted.

When the user explicitly asks for five in a category, provide five numbered slots with honest evidence gaps if fewer supported items exist. Otherwise return the supported count. Do not create extra tasks, invent incidents or present hypothetical benefits as measured results.

## Final response

Lead with delivered outcomes. Include relevant file/artifact links, summarized verification, open blockers and material limits. The message must stand alone without requiring commentary or the saved report. Describe the real Git state when useful; no commit, push, email, publish or live action is implied by `/goodbye`.
