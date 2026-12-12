# Transport decisions

| Transport | Appropriate use | Limits |
| --- | --- | --- |
| Anonymous REST | Public types, pages and supported fields | Private statuses/fields are unavailable; do not infer absence from access restrictions |
| REST with approved authentication | Authorized reads or writes supported by site endpoints | Existing approved secret mechanism only; no credential values in logs |
| GraphQL if installed | Supported queries, and mutations only if actually available and authorized | Public access is not authenticated access; ACF writes depend on actual supported mutations |
| Existing browser cookies plus nonce | Authorized work through the user's active session when API authentication is unsuitable | Nonces/cookies are secrets; browser origin/session constraints still apply |
| Interactive browser UI | Last resort for a supported user workflow | Slow, fragile, and limited to explicitly requested changes |

Reassess per run instead of storing permanent transport overrides. Explain skipped unsupported tiers, failed requests and the evidence behind fallback. A WAF blocking an auth header may affect multiple API styles; switching to GraphQL does not bypass authorization. Stop on access challenges and rate limits rather than retrying through another identity. Missing endpoints may be unsupported, blocked or differently configured; record uncertainty.

For a write, establish object identity and baseline first. Preserve only the minimum rollback payload in ignored local storage. Apply one authorized change, independently read it back, and inspect anonymous/public output at relevant viewports when the change affects rendering. Stop if identity, permissions or read-back differs from expectations. Never assume WordPress/ACF/Elementor/WPCode availability or stale snippet IDs.

Suggested report fields: status, target (redacted if private), operation, transport, transport_reason, http_status, checked_at, observed_result, verification, rollback_reference. Never store credential values or authentication URLs.
