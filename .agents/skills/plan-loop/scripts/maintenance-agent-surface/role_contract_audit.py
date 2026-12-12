"""Audit five-file role contracts without renaming dynamically discovered roles."""
from __future__ import annotations

import json
import sys
from pathlib import Path

# Set before loading a packaged sibling, without requiring caller interpreter flags.
sys.dont_write_bytecode = True

from _workspace_common import agent_area, child_directories, cli_parser, emit, invalid_root, is_link, workspace_profile

CANONICAL_FILES = ("AGENT.md", "RULES.md", "KNOWLEDGE.md", "MEMORY.md", "TASKS.md")


def _required_roles(root: Path) -> tuple[list[str], list[str]]:
    path = (agent_area(root, "role") / "workspace.json" if (agent_area(root, "role") / "workspace.json").exists() else root / ".agents/workspace.json")
    if not path.exists():
        return [], []
    if any(is_link(part) for part in (path, *path.parents)):
        return [], ["Workspace role profile must be a regular local file"]
    try:
        profile = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(profile, dict):
            raise ValueError("Profile must be an object")
        expected = profile.get("required_root_roles", [])
        if not isinstance(expected, list) or any(not isinstance(name, str) or not name.strip() or name in {".", ".."} or any(char in name for char in "/\\\\:") for name in expected) or len(set(expected)) != len(expected):
            raise ValueError("required_root_roles must contain unique directory names")
        return expected, []
    except (OSError, UnicodeError, ValueError):
        return [], ["Invalid workspace role profile: .agents/roles/workspace.json"]


def audit_roles(root_dir: Path) -> dict[str, object]:
    root_dir = Path(root_dir).resolve()
    error = invalid_root(root_dir)
    issues = [error] if error else []
    role_dirs = child_directories(agent_area(root_dir, "role")) if not error else []
    expected, profile_issues = _required_roles(root_dir) if not error else ([], [])
    issues.extend(profile_issues)
    if not error and workspace_profile(root_dir) and not role_dirs:
        issues.append("No root role contracts found for workspace")
    if not error:
        found = {role.name for role in role_dirs}
        for name in expected:
            if name not in found:
                issues.append(f"Missing required root role: .agents/roles/{name}")
    for product in child_directories(root_dir / "03_Product") if not error else []:
        role_dirs.extend(child_directories(agent_area(product, "role")))
    checked = []
    for directory in sorted(role_dirs):
        relative = directory.relative_to(root_dir).as_posix()
        checked.append(relative)
        for name in CANONICAL_FILES:
            path = directory / name
            if not path.is_file() or is_link(path):
                issues.append(f"Missing regular {name} in {relative}")
                continue
            try:
                if (path.stat().st_size == 0 if name == "MEMORY.md" else not path.read_text(encoding="utf-8-sig").strip()):
                    issues.append(f"Empty {name} in {relative}")
            except (OSError, UnicodeError):
                issues.append(f"Unreadable {name} in {relative}")
    warnings = [] if checked or issues else ["No role contracts found"]
    return {"status": "fail" if issues else "warn" if warnings else "pass", "root": str(root_dir),
            "roles_checked": checked, "issues": issues, "warnings": warnings,
            "role_count": len(checked), "issue_count": len(issues)}


def main() -> int:
    args = cli_parser(__doc__).parse_args()
    return emit(audit_roles(args.root), args.json)


if __name__ == "__main__":
    raise SystemExit(main())
