# File ownership and reorganization

Treat a workspace root and each child repository as separate owners. Detect .git
files as well as directories; do not count archives, dependency trees, runtime
mirrors or temporary copies as active projects. A standalone repository is valid.

Keep package manifests, framework configuration and source entrypoints where the
toolchain expects them. Organize documents, source inputs, print assets, reports
and backups under existing documented owners; never force one framework into
another framework's source layout. A file being unreferenced is not evidence it
is disposable. Preserve raw originals and unique deliverables.

Before a move, resolve source and target, reject escaping paths and collisions,
record original hashes and references, and determine which Git index owns it.
After a move, require destination hashes to match, originals to be absent and
references to resolve. Do not use symlinks to hide an unresolved ownership choice.

Delete only authorized, reproducible, unused generated files or verified identical
disposable copies. A nested Git root or unique source blocks automatic deletion.
For recursive operations, check every resolved target stays inside the named scope
and reject reparse points that lead outside it. Preserve active runtime mirrors.

Ignore rules affect untracked files only. Inspect git ls-files and git check-ignore
separately; never stage deletions or untrack files merely to make an audit green.
Report missing Git history as unborn, not corrupt. Preview planned changes before
applying them and preserve enough evidence to explain the final tree.


## Concurrent writers and retained evidence

Pause or redirect cache-producing checks before moving scratch directories. A running test can recreate a just-moved cache; do not mistake the new path for lost files. Save source/target counts and hashes of approved non-private assets. Keep large caches and operational records ignored at their destination; never stage copied credentials or nested Git stores. Reconcile canonical links, retain historical manifests as dated evidence, and record the relocation map. Verify restore/merge in an isolated browser profile using synthetic data; read and write records in one transaction so preview-time snapshots cannot overwrite later edits. Report functional tests separately from agent contract tests.
