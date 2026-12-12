# Search Audit — SEO / GEO / AEO

Use this Codex skill to run an evidence-backed audit of a user-selected website. It reviews traditional search visibility (SEO), generative search readiness (GEO), and answer-oriented content (AEO).

## Use

Ask for a quick or full audit only when the user's request does not already specify one. Confirm public URL scope and page limits before fetching pages. Keep findings grounded in observed pages and distinguish evidence from recommendations.

## Install

Keep the package in a project `.agents/skills/search-audit/` directory or install it at `~/.agents/skills/search-audit/` for user-wide use. Codex discovers the `SKILL.md` entrypoint.

Reports and evidence stay local under an ignored output directory. Do not install dependencies, publish reports or transmit files unless the user explicitly requests that action.
