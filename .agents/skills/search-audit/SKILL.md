---
name: search-audit
description: Audit websites for SEO, GEO, AEO, public-page quality, technical readiness, and public WordPress issues using evidence-based, scoped checks.
---

# Search audit

Use this skill for search visibility, public website quality, or a public WordPress audit. Read only the relevant mode guide and inspect the requested site scope. Ask a scope question only when the target or desired depth is genuinely unclear; do not force a confirmation when the request already defines it.

## Modes

- **SEO / GEO / AEO:** use [the analysis workflow](references/seo-analysis.md). Treat ranking and AI visibility as uncertain; do not claim outcomes from static page checks.
- **Site quality:** use [site quality checks](references/site-quality/legacy/guide.md) and the packaged `bundle/` only when appropriate. Report concrete evidence and scope limits.
- **Public project audit:** use [public audit workflow](references/site-quality/public-audit/guide.md); do not probe authenticated or private areas.
- **WordPress public audit:** combine the public audit workflow with [WordPress checks](references/site-quality/public-audit/references/wordpress.md).
- **WordPress transport choice:** consult [transport selection](references/wordpress-transport-selection/guide.md) when selecting a migration or data transport approach.

## Boundaries

Use available read-only tools first. Network access is scoped to the requested public target; never submit forms, authenticate, mutate a live site, or install dependencies without a separate explicit request. Keep reports local to the target repository's documented ignored output location. Redact credentials, tokens, query secrets, and private account data from findings. Static checks do not certify accessibility, security, ranking, legal compliance, or real-user behavior.
