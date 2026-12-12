# Agent contracts

A role owns AGENT.md (mission/authority/routing), RULES.md (durable rules),
KNOWLEDGE.md (stable verified context), MEMORY.md (dated append-only facts), and
TASKS.md (current work and acceptance criteria). Existing product-specific role IDs
and meaningful additional files remain valid. Do not copy another organization's
memories, task queues, recipients or project configuration into a generic role.

SKILL.md has name and description frontmatter. Describe the actual triggering
workflow, not every related keyword. Put substantial variants in references and
only repeatable mechanics in scripts. State output ownership and authorization
boundaries; never grant privileges through instructions. Do not force arbitrary
question, tool or agent counts onto unrelated future tasks.

Tools accept --root PATH and --json where they operate on repositories. Resolve
defaults from the caller's cwd, not the install directory. Emit one valid JSON
document with status, short counts and actionable paths; keep credentials and
private file contents out of stdout/stderr. Missing dependencies or skipped checks
must not appear as passes. Shared code helpers are not independent CLI tools.

Preserve the local marker and command conventions where valid. Network checks are
separate from static checks, opt-in, target-limited and never a default test side effect.


## Private continuity in clean CI checkouts

A local role may require five files while its private MEMORY.md stays ignored. Do not publish real history to make CI pass. Prepare empty ephemeral memory fixtures in CI only, then validate all role files and assert memory is ignored and untracked. Keep the four public contracts mandatory; missing RULES.md is still a failure. Status/onboarding skills must not bootstrap or fill private memory merely to satisfy this CI convention.
