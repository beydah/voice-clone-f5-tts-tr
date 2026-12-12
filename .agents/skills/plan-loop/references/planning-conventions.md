# Planning workflow and plan contract

## 1. Establish evidence and working boundaries

Resolve the requested root, applicable `AGENTS.md`, README, Git boundaries and current changes. In a multi-repository workspace, state which repository owns each proposed change. Do not treat a parent workspace's Git status as proof about a nested repository.

Choose the user-requested role or the repository's intent-based role. Read only relevant role rules, knowledge and task files. Memory is private continuity, not required reading for every plan. Inspect role documents for concrete contradictions relevant to the task; propose or fix factual issues only when already within scope. Do not rewrite role contracts, append memory, invent tasks or bootstrap a missing `.agents/` system as a planning precondition.

Extract the requested outcome, prior answers, accepted constraints and authorization already present in the conversation. Distinguish requirements from recommendations and draft plans from approved plans.

## 2. Research decision-changing uncertainties

Use current code, manifests, tools and local documentation first. Browse when requested or when current external facts affect correctness. Prefer official technical documentation and primary sources; record the inspected URL, date, finding and impact on this project.

The original five useful research angles remain available:

1. Core technology or domain: authoritative specification and supported behavior.
2. Alternatives: existing solutions, trade-offs and reasons to reuse or avoid them.
3. Implementation: integration points, architecture and concrete patterns.
4. Failure modes: compatibility, privacy, performance and recovery pitfalls.
5. Validation: tests, measurements and observable acceptance evidence.

If five research queries were requested, conduct five distinct queries covering those angles; unavailable searches are recorded as unavailable, never fabricated. Otherwise use only the angles that resolve real uncertainties. Do not crawl a site or read private records simply to fill a research count. Source claims and inferences separately.

An optional research note uses `plan-research-YYYY-MM-DD.md` in the target repository's authorized output area:

```markdown
### Query or inspected source
- Source and observation date:
- Verified finding:
- Project impact / decision informed:
- Remaining uncertainty:
```

Preserve existing same-day notes by appending a distinct dated run. Never copy account bindings, company payloads or transcript histories into reusable planning resources.

## 3. Reuse capabilities before creating them

Inspect relevant skill descriptions, tool help/docstrings, test configuration and existing checks. Use the selection matrices in [creation rules](creation-rules.md). Propose changes during planning; implement them only after the associated work is authorized. Existing assets are valid selections even when no new files are needed.

Capability tiers build on one another: the selected workflow informs tools, and actual risks determine tests. A narrow documentation task may need no new Python helper or test file. A new deterministic transformation may justify both. Preserve a requested five-slot matrix with honest `not needed` or `unavailable` entries when fewer than five assets are relevant.

## 4. Bundle questions informed by research

Ask decisions that change implementation, grouped into one readable block:

| Decision area | Useful question |
| --- | --- |
| Scope | Which behavior, repository or deliverable belongs in this round? |
| Design | Which supported alternative best fits the intended user outcome? |
| Priority and dependency | Which result must be ready first, and what blocks it? |
| Risk and rollback | Which failure is unacceptable and how should recovery work? |
| Done | What observable evidence establishes acceptance? |

When the user explicitly requested five questions, ask five informed questions in one block. Otherwise ask only unresolved material questions; use reasonable stated assumptions for routine choices. Do not re-ask facts already answered. Wait for required decisions before dependent edits while continuing independent preparation. If a question tool imposes a limit, preserve the single bundled block in normal conversation or use the smallest supported set of calls.

## 5. Write the concrete plan

Use the existing repository plan location and format where available. A portable fallback is `.agents/skills/plan-loop/outputs/plan-implementation-YYYY-MM-DD-topic.md` under the target root. Creating this output directory does not imply creating tools, roles, tests or README scaffolding. In an environment where file writes are disallowed, provide the reviewable plan in chat and state that it was not saved.

```markdown
# Intended outcome
## Scope and accepted constraints
## Active role and repository ownership
## Current evidence and relevant documentation findings
## Research summary and remaining uncertainty
## Selected skills / tools / checks
## User decisions and stated assumptions
## Implementation units
| Unit | Owned paths | Behavior/change | Dependency | Acceptance evidence |
## Verification and recovery
## Open decisions / risks
```

List files or bounded path groups, dependencies, existing user edits to preserve and exact verification commands when known. Distinguish required delivery from optional future improvements. For live or hard-to-reverse actions, prepare a reviewable artifact and recovery path before the final required authorization.

Present the plan and wait when this is a planning-only request or an approval checkpoint remains. If execution is already authorized, proceed without asking the same approval again. Do not treat missing optional answers as an excuse to abandon independent authorized work.

## 6. Execute accepted units

Follow dependencies. Delegate only when user or applicable instructions authorize it and exclusive ownership is possible; use [delegation](delegation-model.md). The current runtime and user preferences determine available models and tools; no provider-specific plan mechanism or model tier is required by this workflow.

Update the plan when verified findings change the implementation materially. Keep unverified assumptions visible; do not silently replace the user's outcome with a simpler unrelated deliverable.

## 7. Verify and close the requested scope

Read changed sources, run the relevant existing checks and inspect their actual output. UI work requires rendering and interaction checks appropriate to the changed behavior; external writes require independent read-back when in scope. A delegated completion claim is not verification.

Report completed acceptance criteria with evidence, failures or skipped checks with reasons, and any remaining blocker and needed decision. Unrelated suggestions stay optional. Do not complete an arbitrary task quota, auto-commit changes or describe unfinished work as delegated unless an actual agent owns it.
