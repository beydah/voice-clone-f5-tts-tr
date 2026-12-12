# AI Config Audit

Checklist for `welcome` step A4. Audit only the harnesses the team actually
uses; others are out of scope. Report findings as `file:line - problem - fix`;
fix only bounded, mechanical issues.

## Files in scope

| File | Harness | Purpose |
| --- | --- | --- |
| `AGENTS.md` | Codex, many others; the neutral standard | Project instructions |
| `CLAUDE.md` | Claude Code | Project instructions (can import `AGENTS.md`) |
| `GEMINI.md` | Gemini CLI / Antigravity | Project instructions |
| Codex config (`~/.codex/config.toml`, project `.codex/`) | Codex | Model, approvals, sandbox, MCP |
| `.claude/settings*.json` | Claude Code | Permissions, hooks, env |
| `.agents/skills/*/SKILL.md` | all | Workspace skills |
| `.agents/roles/*` | all | Role documents |

## Checks

1. **Single source of truth.** Instructions live in one file; the others point to
   it or import it. Flag copies that have drifted apart.
2. **Contradictions.** Two files giving opposite commit, test or style rules.
3. **Paths exist.** Every path, command, script and tool named in instructions
   resolves in the repo.
4. **Skill descriptions.** Each has `name` and `description` frontmatter, the
   description states concrete trigger phrases and what the skill does NOT do.
5. **Local vs global skills.** A local copy under a harness-specific folder that
   should live in `.agents/skills/`; a local skill duplicating a global one.
6. **Boundaries stated.** Always / ask first / never lists: commit rules, push
   rules, forbidden paths, secret handling.
7. **Size and clarity.** Instruction files short enough to read in full; long
   reference material moved into linked files.
8. **Permissions and hooks.** Allowlists not overly broad (no blanket shell
   access); hooks do not silently bypass safety checks.
9. **Secrets.** No tokens, keys or passwords in any instruction file, config or
   skill; report file name and risk only, never the value.
10. **MCP and tools.** Configured servers are still used and documented; no
    credentials inline.

## Output

```
| # | File | Finding | Severity | Proposed fix |
```

Produce at most three AI-config proposals in the first-time run (What / Evidence /
Done when / Risk). No evidence, no proposal.
