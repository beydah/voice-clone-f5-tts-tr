# First-Time Setup — Bootstrap Checklist

Detailed contract for `welcome` Path A (steps A1-A3). Everything is "create only
what is missing, never overwrite".

## A1. Project detection

| Signal | Reads as |
| --- | --- |
| `package.json` | Node project (check `scripts`, workspaces for monorepo) |
| `pyproject.toml`, `requirements.txt` | Python |
| `go.mod`, `Cargo.toml`, `composer.json`, `Gemfile` | Go, Rust, PHP, Ruby |
| Several manifests in sibling folders | monorepo or multi-repo workspace |
| `Dockerfile`, `docker-compose.yml`, CI folder | deployment surface |

Count surfaces with Glob: routes/pages, API handlers, tests, source files. Skip
`node_modules/ .git/ dist/ build/ .next/ vendor/ .venv/ __pycache__/`. Read
the project README (root or `docs/README.md`), `CONTRIBUTING.md`, a few `docs/**/*.md` and `CHANGELOG.md`; stop
after the picture is clear.

## A2. `.agents/` skeleton

```
.agents/
  README.md            create only if this and docs/README.md are both missing
  roles/<NN_role>/     AGENT.md RULES.toon KNOWLEDGE.toon MEMORY.toon TASKS.toon
  skills/welcome/      outputs/ state/
  tools/               python tools: argparse, --json, mandatory `status` field
  tests/               pytest, marked static or live
```

Checklist:

- [ ] `.agents/` created only if missing; existing files untouched.
- [ ] Role folder named `NN_kebab-case`; files as stubs (see `role-files-guide.md`).
- [ ] `MEMORY.toon` first dated entry: "role created from first /welcome run".
- [ ] `skills/welcome/outputs/` and `state/` exist (plural names).
- [ ] Skill sync / global install reported in one line.

## Git baseline (before any write)

1. No git: write a stack-appropriate `.gitignore` (at least `.env*`, OS and
   editor junk, build and dependency folders), `git init`, inspect
   `git status` for secrets, build output and database files, then commit
   `chore: baseline commit`.
2. Git present: read `git log -3` and `git status --porcelain`. Uncommitted work
   means every later edit is flagged "made on top of uncommitted work".
3. Stage by file name; verify with `git log -1 --oneline`.

## A3. Bounded docs fixes

Allowed:

- Broken relative link or inline path in a `*.md` file: if exactly one file with
  that basename exists, rewrite the path; otherwise list as `needs_review`.
- A verifiable fact that contradicts code or CI (version, count, command output):
  update the doc to match the running truth.

Forbidden: deleting sections, rewriting files, reinterpreting decisions or
requirements, adding secrets, touching dated history (changelog, logs).

Log each edit in `outputs/docs-changes.toon`:

```
YYYY-MM-DD | file:line | before -> after | reason / source
```

## Ending the run

Write `state/context.toon` (HEAD SHA, date, mode, role, ten-line project summary)
and the dated report so the next `/welcome` detects "returning".
