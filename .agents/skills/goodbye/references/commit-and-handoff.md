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
