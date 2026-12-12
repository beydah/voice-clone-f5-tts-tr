# Meaningful proof

Use tmp_path synthetic repositories to test alternate root names, standalone and
nested Git boundaries, missing/empty role files, malformed metadata, broken relative
links, invalid CLI arguments and exact stdout JSON. Secret canary fixtures must not
be opened by metadata-only audits or copied into output.

Require a known broken fixture to fail before accepting the fix. Retain existing
valid tests. A syntax parser is not evidence of runtime CLI behavior; a green static
contract is not evidence of application behavior, remote RLS, delivery or deployment.
Run only checks relevant to the change; report commands, exits and remaining limits.
