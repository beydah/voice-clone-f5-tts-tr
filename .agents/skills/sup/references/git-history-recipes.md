# Git History Recipes

Read-only commands for `sup` Step 1-2. Replace dates with real ones. Prefer
one-day windows and `--shortstat`; use `git show` only for one or two commits
whose meaning is unclear.

## Yesterday's commits (one repo)

```bash
git log --since="YYYY-MM-DD 00:00" --until="YYYY-MM-DD 00:00" \
  --pretty=format:'%h | %ad | %an | %s' --date=format:'%H:%M' --shortstat
```

Relative form (GNU date): `--since="yesterday 00:00" --until="today 00:00"`.

## Variants

| Need | Command |
| --- | --- |
| Per-author counts | `git shortlog -sn --since="..." --until="..."` |
| Files touched in a window | `git log --since="..." --until="..." --name-only --pretty=format:` then sort -u |
| One commit's meaning | `git show --stat --format=%B <sha>` |
| Diff size between two points | `git diff --shortstat <sha1>..<sha2>` |
| Changed file list since a saved SHA | `git diff --name-status <sha>..HEAD` |
| Last day with activity | `git log -1 --date=short --pretty=%ad` |
| Activity by day (last 14) | `git log --since="14 days ago" --date=short --pretty=%ad \| sort \| uniq -c` |
| Other branches' work | `git log --all --since="..." --until="..." --oneline` |
| Uncommitted work | `git status --porcelain` and `git diff --stat` |
| Stale branches | `git branch --sort=-committerdate --format='%(refname:short) %(committerdate:short)'` |
| TODO/FIXME left in code | `git grep -n -E "TODO\|FIXME"` |

## Cross-repo (workspace with nested repos)

```bash
for d in */; do
  [ -d "$d/.git" ] || continue
  echo "== $d"
  git -C "$d" log --since="YYYY-MM-DD 00:00" --until="YYYY-MM-DD 00:00" \
    --pretty=format:'%h %ad %s' --date=format:'%H:%M' --shortstat
done
```

Nested repos are separate histories; commits and push approvals are per repo.

## Interpreting

- Merge several commits of the same work into one row.
- Rewrite subjects as what changed, in plain words; do not paste messages.
- Classify major vs minor with `prioritization-rubric.md`.
- Timezones: `%ad` uses the commit's author timezone; add `--date=local` to
  normalise to the machine.
- "Yesterday" with no commits: take the latest active day and state its date.

## Safety

Read-only commands only in the investigation phase. Never rewrite history, never
`git add -A`, never force push.

## Repo copy and commit details

- If the working directory has `.agents/skills/` but no `sup/`, copy the global `sup/SKILL.md`
  and `references/` into it (canonical source if no global copy: the main workspace's
  `.agents/skills/sup/`) and say so in one line. If `.agents/skills/` does not exist, create
  nothing: that repo does not use the pattern.
- Continuity cache (only if `.agents/skills/welcome/` exists): before committing, overwrite
  `.agents/skills/welcome/state/context.toon` in the `/goodbye` Step 4b format (HEAD SHA,
  yesterday/today summary, open items). Local and ignored; no secrets.
- Commit with `git status --porcelain` read first and files staged by name. Confirm with
  `git log -1 --oneline`; `fatal: renaming pack` style maintenance noise does not mean failure.
- Nested sub-project repos are committed in their own git; ask push approval per repo that has
  a remote. If push is declined, the commit stays.
