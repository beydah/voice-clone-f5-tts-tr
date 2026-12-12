# Target, local variants and language

Resolve the target from the user's explicit path; otherwise use the caller's current directory. Never infer the target from the installed skill location. Confirm the nearest Git root without adopting its parent repository for an independent project. A directory without Git is valid input.

Read the target AGENTS.md chain and its declared layout before looking for local capability overrides. Workspaces may use `.agents/skills`, `.agents/skills`, or a documented alternative. Prefer the relevant local variant when it adds project-specific instructions; it must not override the user's scope. Do not copy or install a skill merely to invoke it.

The skill package and instructions are English. Respond in the language explicitly requested by the user, otherwise follow the conversation language; Turkish output is supported. Preserve paths, identifiers and technical names. Do not translate or rewrite stored source documents as a side effect.

Use current Git/manifest evidence rather than historical inventory counts. Do not recreate removed products, tools, directories or remotes from old task notes. An unknown or missing component is a finding, not permission to bootstrap it.

If a report is authorized, use the target's documented output location. A local singular layout uses `.agents/skills/<skill-name>/outputs/`; a plural layout uses `.agents/skills/<skill-name>/outputs/`. If neither is documented, return the report in chat or use the user's explicit destination. Installed skill directories never hold task output.

Keep file discovery small: top-level metadata, applicable guidance, manifest and relevant dirty paths. Read private role memory only for task-specific continuity. Never enumerate browser profiles, global session stores, secrets or unrelated repositories for context. Source organization does not authorize stage/commit/push, email, deployment or live writes.
