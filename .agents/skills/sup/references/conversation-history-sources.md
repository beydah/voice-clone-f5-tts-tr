# Conversation History Sources

Secondary evidence for `sup` Step 1-2: work that never became a commit
(research, live changes, decisions). Best effort; a missing folder is not an
error. Read only the **tail** of the newest session file, never the whole file,
and never copy secrets.

## Locations

| Harness | Where | Format |
| --- | --- | --- |
| Claude Code | `~/.claude/projects/<encoded-cwd>/*.jsonl` (path separators in the working directory become `-`); also `~/.claude/plans/` and `~/.claude/tasks/` | One JSON object per line: user and assistant messages, tool calls |
| Codex | `~/.codex/sessions/<year>/<month>/<day>/*.jsonl` | JSONL events |
| Antigravity / Gemini | `~/.gemini/antigravity/brain/<id>/` (task and plan Markdown files), conversation files alongside | Markdown and protobuf-like blobs; read the Markdown only |

On Windows `~` is the user profile directory. Verify folder names with a listing
instead of assuming them; encoding rules vary by version.

## Finding the newest session

```bash
ls -t ~/.claude/projects/<encoded-cwd>/*.jsonl | head -3
```

Filter by modification date to the "yesterday" window:
`find <dir> -name '*.jsonl' -newermt "YYYY-MM-DD 00:00" ! -newermt "YYYY-MM-DD+1 00:00"`.

## Reading cheaply

```bash
tail -n 60 <file>.jsonl
```

Extract text fields only (for example with `python -c` and `json.loads` per
line, printing `message.content` text), skipping tool output blobs. Look for:

- last user request and last assistant conclusion;
- unfinished task-list items;
- decisions ("we agreed", "do not do X");
- research or live-site changes with no matching commit.

## What to record

One sentence per finding with the date; no quotes longer than a phrase; no
credentials, tokens or personal data. If a session mentions a secret, note only
"session contains a secret; not copied".

## Budget

Newest one or two sessions per harness, tail only, under 30 seconds. If it does
not answer quickly, drop it; git history is the primary source.
