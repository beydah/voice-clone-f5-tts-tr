# Harness session sources (best effort)

Read-only. Missing folders are normal; note them in one line and move on.
Never copy secrets found in transcripts.

## Claude Code

- Transcripts: `~/.claude/projects/<encoded-root>/*.jsonl`. The folder name is
  the root path lower-cased with `:` `\` `/` `_` turned into `-` (match by
  closeness, not exact formula). Confirm by the `"cwd"` field of a
  `"type":"user"` line. Sub-repos have their own folders; use only the one
  matching the analysis root.
- Last context: `tail -n 200` of the newest `.jsonl`; take the last user and
  assistant messages.
- Task lists: `~/.claude/tasks/<session-id>/N.json`; `status != "completed"`
  = unfinished, non-empty `blockedBy` = blocked. More reliable than prose.
- Plans: `~/.claude/plans/*.md`, last 7 days or newest 3–5 that look related.
- Project memory: `~/.claude/projects/<encoded-root>/memory/MEMORY.toon`.

## Codex

- Sessions: `~/.codex/sessions/YYYY/MM/DD/*.jsonl` (rollout files). Filter by
  the `cwd` recorded in the session meta line; read the tail for the last
  exchange and any plan/todo updates.
- Workspace marker: `.codex/` in the repo.
- Global skills: `~/.codex/skills/`.

## Antigravity / Gemini

- Brain: `~/.gemini/antigravity/brain/<conversation-id>/` (task.md,
  implementation_plan.md, walkthrough.md and logs). Pick conversations whose
  files mention the analysis root; newest first.
- Workspace marker: `.antigravity/` or `GEMINI.md`.
- Global skills: `~/.gemini/antigravity/skills/`; workspace skills:
  `.agents/skills/`.

## On Windows

`~` is `%USERPROFILE%` (e.g. `C:\Users\<user>`). In Git Bash use `$HOME`.
