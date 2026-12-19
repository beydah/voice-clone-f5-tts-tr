# Data sources

Read this when adding or checking a fact in the artifact. Every number on the
page must trace to one of the sources below, extracted by the build script.

## 1. Fact registry

Keep a table in the script (or LOCAL.md) mapping each displayed fact to its source and query.

| Fact | Source type | Extraction | Check |
|---|---|---|---|
| Table / column count | Database schema | `information_schema` or the ORM's metadata | Compare with the migration files |
| Row counts | Database | `SELECT COUNT(*)` per table, read-only account | Same query re-run by the verifier |
| File counts, sizes | Inventory folders | Walk the tree, apply the documented include/exclude globs | Re-run `find`/`ls` independently |
| Commits, dates, authors | Git history | See section 3 | Compare with `git log` by hand |
| Statuses, owners | Tracker or role files | Parse the file the project names | Open the source record |

## 2. Schema and row counts

- Use a read-only connection; never print the connection string.
- Record the schema as `table -> columns (name, type, nullable) -> keys`; render relations from foreign keys, not from naming guesses.
- Row counts are taken once per build, with the capture time stored so the page can say "as of <date>".
- Large tables: use the exact count only if cheap; otherwise label an estimate as "approx." and say how it was obtained.
- Exclude test, soft-deleted or seed rows only if the exclusion is stated on the page.

## 3. Git history extraction patterns

```bash
# commits per week (ISO week), no merges
git log --no-merges --date=format:%G-W%V --pretty=format:%ad | sort | uniq -c

# changes in a period, one line each
git log --no-merges --since="2026-01-01" --until="2026-01-08" --pretty=format:"%h|%ad|%an|%s" --date=short

# files touched most
git log --since="30 days ago" --name-only --pretty=format: | sort | uniq -c | sort -rn | head -20

# lines added / removed in a period
git log --since="7 days ago" --numstat --pretty=format: | awk '{a+=$1; d+=$2} END {print a, d}'

# last commit date for a path (stable "generated on" value)
git log -1 --format=%cs -- path/
```

Rules: pin the range with explicit dates or refs; exclude generated and vendored paths with pathspecs (`-- . ':!dist' ':!*.lock'`); never include author emails; fail if the repository is a shallow clone and history is needed.

## 4. Inventories

Define what counts: extensions, folders, ignore rules. Output a stable sorted list so counts and diffs are reproducible. Store only relative paths.

## 5. Narrative text

Narrative (titles, explanations, risk notes) is written by hand inside the build script and may reference facts only through variables, never retyped numbers.
