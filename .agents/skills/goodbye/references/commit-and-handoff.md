# Commit and Hand-off

Procedure for `goodbye` Steps 4b-5 and the closing summary.

## Order

1. Doc and memory fixes first, so the commit contains them.
2. Continuity cache (if the repo uses a `welcome` skill): overwrite
   `.agents/skills/welcome/state/context.toon` with current HEAD, latest work
   (3-5 items) and open items. Never write secrets.
3. Commit without asking. A commit is local and reversible.
4. Ask one line only before push.

## Commit procedure

```bash
git status --porcelain
```

- Nothing to commit: say so and continue.
- Otherwise list files to stage and the proposed message, stage **by name**,
  commit. Never `git add -A` or `git add .`: another session may have staged
  files, and `git commit` takes the whole index.
- Read `git status --porcelain` right before committing; take only your own files.
- Never stage `.env`, key files, credential files or secret folders.
- Message style: follow the repo's `git log` and its rules file (language,
  prefixes such as `docs:` `feat:` `fix:` `refactor:`). Summarise what changed
  and why.
- Verify with `git log -1 --oneline`; do not trust command output. Maintenance
  errors such as `fatal: renaming pack` can look like failures yet leave the
  commit intact.
- Hook failure: find the cause, fix, retry. Never `--no-verify`.
- Never `--force`, `reset --hard` or `rebase -i`.

## Push

```bash
git remote -v
```

Remote exists: ask one line ("Push to origin/<branch>?"). No remote: do not ask.
No upstream: tell the user and get approval before `push -u`.

## Multi-repo sessions

Commit in every affected repo, each with its own rules. Changes inside nested
product repos belong to that repo's own git history.

## Hand-off summary template

```
## Doc improvements
fixed N, needs_review K (or "no structure, skipped")

## 5 skills you could have used today
skill / when it would have helped / how to trigger

## Context/prompt engineering - 5 tips
observation / why it matters / suggestion

## 5 tasks for tomorrow
what / evidence / why tomorrow

## Git
commit <hash> <message>; push: asked | pushed | no remote
```

Keep it short; the chat is the hand-off, not a report file.

## Tomorrow's tasks (Step 4)

Exactly five, from today's unfinished work, "look later" topics, unresolved problems,
uncommitted changes, TODO/FIXME markers and Step 1 `needs_review` items. Each: what (one
sentence starting with a verb), evidence (session moment or `file:line`), why tomorrow. No task
without evidence; report fewer if five do not exist. A problem seen for the third time (this
session or in `MEMORY.toon`) earns a task that turns it into a rule or skill update. Before
suggesting an apparently open task, grep `MEMORY.toon` and `docs/CHANGELOG.md` for a closure
record.

## Continuity cache (Step 4b)

Only if `.agents/skills/welcome/` exists. Right before the commit, overwrite (never append)
`.agents/skills/welcome/state/context.toon`; `/welcome` compares its SHA with
`git rev-parse HEAD`. Keep it local and ignored, never with secrets.
`scripts/tomorrow_tasks.py --summary --since midnight` prints the `latest` block.

```toon
HEAD: "<current SHA>"
Date: "<YYYY-MM-DD>"
Mode: returning
Role: "<active role>"
summary: []
latest: []
open: []
```
