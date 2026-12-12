# Role Files Guide

Contracts for `.agents/roles/<NN_role-name>/`. Used by `welcome` (A2, B4) and by
sibling skills that read roles. Folder name: two digits, hyphen, kebab-case
(`01_product-manager`).

| File | Purpose | Edit policy |
| --- | --- | --- |
| `AGENT.md` | Who the role is, what it decides, what is out of scope, write scope | Update when authority or scope genuinely changes |
| `RULES.toon` | Bullet list of working rules for this role | Append a bullet when the user states a new rule, then follow it |
| `KNOWLEDGE.toon` | Durable domain/technical facts | Edit to keep true; remove what is false; no secrets |
| `MEMORY.toon` | Dated decision log | **Append-only**; never rewrite earlier entries |
| `TASKS.toon` | Open and closed work items | Tick items only with evidence (commit, test, file) |
| `PLAN.toon` (optional) | Current plan | Finished or stale sections move to `PLAN-archive.toon` |

## Stub contents

`AGENT.md`:

```markdown
# <Role title>
- Who I am: <one line>
- What I decide: <list>
- Out of scope: <list>
- Write scope: <paths I may edit>
```

`RULES.toon`: `- <rule> (source: user, YYYY-MM-DD)`

`MEMORY.toon`: `## YYYY-MM-DD` then `- <decision, with reason, in one or two lines>`

`TASKS.toon`:

```markdown
## Open
- [ ] <verb-first task> - evidence: <file or link>
## Done
- [x] <task> - <commit or test>
```

## Review checklist (bounded: max 5 fixes per run)

1. Factual accuracy: any claim contradicting code, git history or live state?
2. Stale references: deleted files, removed tools, roles that no longer exist?
3. Missing records: a decision, task or fact from this session not yet written?
4. Duplicated or contradicting rules between `RULES.toon` and `AGENT.md`.
5. Unlinked plans in skill `outputs/` folders that need a `TASKS.toon` item.

If unsure a claim is true, do not change it; note "needs verification".
Anything larger than a small fix becomes a proposal, not an edit.

## Role adoption

- Argument matches a role folder or title (ignore case and punctuation): adopt it.
- Ambiguous or unmatched: list candidates and ask.
- Argument but no role system: adopt it as a perspective; create the folder only
  with the user's agreement.
- No argument: list roles and ask; never pick a default.
