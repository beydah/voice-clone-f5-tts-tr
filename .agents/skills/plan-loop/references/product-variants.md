# Product skill variants

Self owns the shared workflows; each product's `.agents/skills/` is discovered
and used within that independent repository. Compare behavior and evidence,
not hashes alone, before changing a local variant. Read the product's own
instructions and preserve its uncommitted work.

| Product | Intentional differences | Owner and reconciliation |
| --- | --- | --- |
| beydah | Profile repository and its local Git context | Product-local skills; apply shared workflow fixes where relevant. |
| beydahsaglam | Personal website and local delivery rules | Product-local lifecycle skills; preserve site-specific boundaries. |
| idrisogullari | WordPress pages, WPCode and no Elementor | Product-local skills; preserve source paths and live-publication boundaries. |
| loopest | Monorepo source precedence, roles and product audit contracts | Product-local skills; maintain the tested local policy and evidence order. |
| sutlab | Next.js, Supabase security and release-specific workflows | Product-local skills; preserve local service and deployment boundaries. |
| voice-clone_f5-tts_tr | Audio/voice project context | Product-local skills; apply shared fixes without modifying model or media data. |

Shared Codex behavior changes such as `$skill-name` invocation, actual Plan
mode restrictions and safe question handling should be reconciled into local
variants unless a more specific product rule is necessary. Product-specific
paths, brand tokens, safety constraints and validation commands remain local.
