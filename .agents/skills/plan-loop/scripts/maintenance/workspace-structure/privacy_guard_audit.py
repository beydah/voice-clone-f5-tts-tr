"""Audit sensitive path metadata against each repository's actual Git ignore rules.

No file content is opened: ls-files and check-ignore determine tracked/protected state.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path, PurePosixPath

sys.dont_write_bytecode = True

from _workspace_common import EXCLUDED_DIRS, cli_parser, emit, git, invalid_root, is_link, repositories

SENSITIVE_PATTERNS = [".env", ".env.*", "*.pem", "*.key", "id_rsa", "id_ed25519", "*secret*", "*credential*"]


def _sensitive(path: str) -> str | None:
    parts = PurePosixPath(path.replace("\\", "/")).parts
    lowered = tuple(part.lower() for part in parts)
    name = lowered[-1] if lowered else ""
    if name in {"readme.md", "guide.md", "agents.md", ".gitkeep"} or (name.startswith(".env") and name.endswith(".example")):
        return None
    if name == ".env" or name.startswith(".env."):
        return "Sensitive file"
    if name in {"id_rsa", "id_ed25519", "pass.txt", "passwords.txt"} or Path(name).suffix in {".pem", ".key", ".p12", ".pfx"}:
        return "Sensitive file"
    if lowered and lowered[0] == "01_brain" and any(part in {"finance", "health", "secrets"} for part in lowered[1:-1]):
        return "Private brain record"
    # Source/docs that implement or explain an audit are not credential records.
    if Path(name).suffix in {".py", ".js", ".ts", ".tsx", ".jsx", ".mjs", ".ps1", ".md", ".rst"}:
        return None
    if re.search(r"(^|[._-])(secrets?|credentials?|passwords?)([._-]|$)", name):
        return "Sensitive file"
    return None


def _local_sensitive(repo: Path) -> set[str]:
    found = set()
    for current, directories, files in os.walk(repo, followlinks=False):
        base = Path(current)
        directories[:] = [name for name in directories if name.lower() not in EXCLUDED_DIRS
                           and name != "03_Product" and not is_link(base / name)]
        for name in files:
            path = base / name
            if is_link(path):
                continue
            relative = path.relative_to(repo).as_posix()
            if _sensitive(relative):
                found.add(relative)
    return found


def audit_privacy(root: Path) -> dict[str, object]:
    root = Path(root).resolve()
    error = invalid_root(root)
    violations = [error] if error else []
    warnings = []
    repos = repositories(root) if not error else []
    reports = []
    for repo in repos:
        label = repo.relative_to(root).as_posix()
        prefix = "" if label == "." else label + "/"
        listed = git(repo, "ls-files", "--cached", "-z")
        if listed.returncode:
            warnings.append(f"Cannot inspect Git index: {repo}")
            continue
        tracked = set(filter(None, listed.stdout.split("\0")))
        sensitive_tracked = sorted(path for path in tracked if _sensitive(path))
        for path in sensitive_tracked:
            violations.append(f"{_sensitive(path)} tracked in git: {prefix}{path}")
        local = _local_sensitive(repo) - tracked
        ignored = set()
        if local:
            checked = git(repo, "check-ignore", "--no-index", "--stdin", "-z", input_text="\0".join(sorted(local)) + "\0")
            if checked.returncode not in (0, 1):
                warnings.append(f"Cannot verify Git ignore rules: {repo}")
            else:
                ignored = set(filter(None, checked.stdout.split("\0")))
                for path in sorted(local - ignored):
                    violations.append(f"{_sensitive(path)} is not ignored by Git: {prefix}{path}")
        reports.append({"path": str(repo), "tracked_sensitive_count": len(sensitive_tracked),
                        "local_sensitive_count": len(local), "ignored_sensitive_count": len(ignored)})
    if not repos and not error:
        warnings.append("No repositories found; Git protection could not be verified")
    return {"status": "fail" if violations else "warn" if warnings else "pass", "root": str(root),
            "violations": violations, "warnings": warnings, "violation_count": len(violations),
            "warning_count": len(warnings), "repositories": reports}


def main() -> int:
    args = cli_parser(__doc__).parse_args()
    return emit(audit_privacy(args.root), args.json)


if __name__ == "__main__":
    raise SystemExit(main())
