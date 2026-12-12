# WordPress transport and release boundaries

Inspect the project's real stack first; Elementor is not a universal WordPress
assumption. Preserve its source/snippet/page conventions and translate them into
the target's existing workflow rather than creating parallel source owners.

Prefer documented REST plus an already configured Application Password for authorized
authenticated operations. Public anonymous REST discovery is appropriate for public
content. Use GraphQL only when the verified endpoint exposes the authorized public
fields; never expose private ACF/customer data for convenience. Browser cookies and
X-WP-Nonce or logged-in browser operation are fallback transports within the user's
existing authorization, not permission to expand access or evade a failed guard.

Read-only discovery comes first. A transport failure is evidence to diagnose, not an
instruction to install plugins, disable security or guess a custom login path.
Before an authorized live write, establish an appropriate fresh backup/restore path,
use a bounded change and independent read-back, verify public behavior, and retain
rollback evidence. Report limitations if the environment cannot establish them.
