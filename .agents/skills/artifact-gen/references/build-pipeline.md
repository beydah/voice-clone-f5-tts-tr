# Build pipeline

Read this at the start of every run, and when a build is failing or non-deterministic.

Source of truth -> build script -> generated HTML -> verify -> publish.

## 1. Stages

| Stage | Input | Output | Gate |
|---|---|---|---|
| Collect | Database schema, row counts, file inventory, git history ([data-sources.md](data-sources.md)) | In-memory facts / a facts JSON | Fail loudly if any source is missing; never fabricate a number |
| Compose | Facts + narrative text kept inside the build script | One HTML string | Narrative is hand-written only in the script, never in the output |
| Write | HTML string | Single file in the outputs folder | Deterministic: same inputs give byte-identical output (stable ordering, no timestamps except an explicit "generated on" from an argument or the last commit date) |
| Verify | Output file + source | Pass/fail report | [verification-checklist.md](verification-checklist.md) |
| Publish | Verified file | New version of the artifact + local copy | [publishing.md](publishing.md) |

## 2. Rules

- Never edit the generated file by hand. Change the data, the narrative or the script, then rebuild.
- The build is idempotent: running it twice leaves the same file. Rebuild from scratch, never patch the previous output.
- One script owns its declared outputs and nothing else in the outputs folder.
- Keep the script single-purpose: collect functions return plain data; one render function turns data into HTML; no network calls at build time unless the project documents them.
- No secrets or connection strings in the script output; redact personal data.
- Pass dates, paths and thresholds as arguments or constants at the top, not scattered literals.

## 3. Resolving the entry point

1. Read the project's `LOCAL.md` for command, working directory, inputs and outputs.
2. If missing, look for `tools/**/build*.py`, `scripts/build*`, or `package.json` scripts. Ask before running anything that writes outside the outputs folder.
3. Run once, read the exit code and the printed summary (files written, counts used).

## 4. Typical failure causes

| Symptom | Likely cause | Fix |
|---|---|---|
| Different output on every run | Unordered dict/set, timestamps, random ids | Sort keys, pass the date in, seed ids from content |
| Counts differ from source | Stale cache, wrong filter, counting soft-deleted rows | Recount with the same query the script uses; fix the query |
| Missing section | Source file renamed | Fail with a clear message instead of skipping |
| Encoding garbage on Windows | Shell heredoc or default codepage | Write with `encoding="utf-8"`; set `PYTHONIOENCODING=utf-8` |
