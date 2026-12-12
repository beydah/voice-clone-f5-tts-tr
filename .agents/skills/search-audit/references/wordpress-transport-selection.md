---
name: wp-data-transport-ladder
description: Determines which transport layer to attempt and their fallback order when reading or writing WordPress data.
---

# WordPress Data Transport Ladder

When reading or writing data from/to a WordPress site, there are **four tiers** in a fixed fallback sequence. If a tier fails, fallback to the next tier occurs; which tier was selected and why must **always be reported**, never silently downgraded.

## The Ladder

| # | Tier | When It Operates | Limitations |
|---|---|---|---|
| 1 | **REST + Application Password** (`Authorization: Basic`) | Default. Access to all post statuses and all ACF fields. | Inoperable if host WAF blocks the `Authorization: Basic` header. |
| 2 | **GraphQL** (`POST /graphql`) | When Tier 1 is blocked. | Without authentication, only **public** content is returned. ACF fields **cannot be written** (WPGraphQL for ACF mutation unsupported). If the same `Basic` header is blocked, GraphQL cannot authenticate either. |
| 3 | **Browser Cookie + `X-WP-Nonce`** | When Tiers 1–2 cannot authenticate. | Requires an active wp-admin session by the user. No password sent; utilizes existing session cookies + page-embedded nonce. |
| 4 | **Agent Browser / Headless Automation** (`chrome-devtools-mcp` or environment browser tool) | When Tiers 1–3 fail. | Fully interactive; unscalable and slow. Strictly a last resort. |

## Rules

1. **Never skip tiers.** Do not jump to Tier 3 without attempting Tier 2; do not jump to Tier 4 without attempting Tier 3.
2. **Every fallback must be justified.** Output must record which tier was attempted, the HTTP status code received, and the exact failure reason. Fields `transport` and `transport_reason` are mandatory.
3. **The ladder floats back up dynamically.** When blocks are removed (e.g. host WAF rule exemption), Tier 1 must resume automatically; never hardcode permanent overrides like "always use Tier 3". The decision is evaluated per run.
4. **Tiers 3 and 4 require user involvement.** In automated runs, falling back to these tiers must yield `needs_review` and state clearly what is required from the user (e.g. "open active wp-admin session in browser"). Never request passwords, perform credential logins, or scrape login forms.
5. **Never fabricate missing data.** If no tier can retrieve data, leave fields empty or flag them explicitly as "sample/missing". Never present estimates as real data.

## Measured State (2026-08-27)

| Site | Tier 1 REST+Basic | Tier 1 REST anon | Tier 2 GraphQL anon | Tier 2 GraphQL+Basic |
|---|---|---|---|---|
| ingilteredil.com | **200** | public | 200 | 200 |
| maltadil.com | **503** | public | 200 | **503** |

On maltadil, the `Authorization: Basic` header is blocked server-side by the WAF and **the same block affects GraphQL** — meaning Tier 2 does not solve Tier 1's authentication hurdle; it only rescues unauthenticated public reads. Any task requiring authentication falls back to Tier 3.

Diagnostic evidence: REST 503 evidence package under `03_Product/maltadil/docs/`.

## Done Criteria

- [ ] Tool output includes `transport` and `transport_reason` for each product.
- [ ] If Tier 1 fails, the returned HTTP status code is recorded in output.
- [ ] When Tiers 3/4 are needed, user requirements are stated in a single clear sentence.
- [ ] If no tier succeeds, the target field is marked empty/missing; no fabricated figures.
- [ ] Authentication credentials are never written to logs or outputs.
