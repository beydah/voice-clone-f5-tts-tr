---
name: site-check-up
description: Run a scoped website quality review covering content, accessibility, layout, browser errors and supported performance signals. Use for /site-check-up or an explicit request to inspect one or more public sites.
---

# Site check-up

Inspect only the sites and pages the user named or approved. Follow the target workspace's `AGENTS.md`; use its local audit tools when they match this task. A website review does not authorize edits, account access, form submission, publication or deployment.

## Scope before network access

If the request does not establish them, ask in one short batch:

1. Which public domains and page types should be included?
2. What is the page cap and how should pages be sampled?
3. Which language editions should be checked?
4. Which interactions are in scope? Exclude sign-in, forms, checkout and destructive actions by default.
5. May the audit make restrained public page requests, and what request delay or exclusions should apply?

Do not assume a site list from examples, prior tasks, account data or another workspace. Keep scope in the current conversation or a task-specific ignored output file; do not create a persistent site manifest unless the user asks.

## Review sequence

1. Inspect the relevant local audit-tool `--help` and workspace instructions. Confirm the selected URLs and page cap before requests.
2. Use the existing read-only helpers and browser tools. Network is off until the user has requested a live review and the scope is clear. Do not install packages, download dictionaries, change user-agent identity, bypass access controls, or retry after 403/406/429, CAPTCHA, WAF or other host blocks.
3. Review representative wide and narrow viewports for hierarchy, overflow, clipping, spacing, contrast, keyboard access, labels, image alternatives, links and language consistency. Separate observed evidence from automated candidates.
4. Record browser console errors, failed requests and available performance measurements with method and limits. Do not infer field performance, rankings or search demand from a single run.
5. Consolidate findings by user impact. Each finding should include the URL, viewport, reproducible observation, severity, evidence, suggested action and how to verify it.

Only submit reversible, explicitly authorized interactions. Do not enter personal data, submit forms, sign in, pay, modify accounts, or alter the site.

## Output and follow-up

Save a report and evidence only when requested, under the target skill's ignored `outputs/` directory using the workspace's filing rules. Return the report in chat or provide a local file link. External artifact publishing and site changes require a separate explicit request. State which pages were checked, which checks were skipped, any access limits, and what the evidence cannot establish.

The bundled helpers are optional and should be used only when their dependencies are already available. Never copy them into `.agents/tools/`, install the skill into a target repository, or download dependencies automatically. The user-facing report may be Turkish or another requested language; keep skill instructions in English.
