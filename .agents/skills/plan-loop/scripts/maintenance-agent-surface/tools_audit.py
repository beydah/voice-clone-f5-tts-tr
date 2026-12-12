"""Statically audit Python command syntax and CLI contracts, including local helpers."""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True

from _workspace_common import agent_area, cli_parser, emit, is_link


def _local_imports(tree: ast.AST, paths: dict[str, Path], used_only: bool = False) -> set[str]:
    names = set()
    called_names = {node.func.id for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)}
    called_modules = {node.func.value.id for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module in paths:
            if not used_only or any((alias.asname or alias.name) in called_names for alias in node.names):
                names.add(node.module)
        elif isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names if alias.name in paths and (not used_only or (alias.asname or alias.name) in called_modules))
    return names


def _has_main(tree: ast.AST) -> bool:
    return any(isinstance(node, ast.FunctionDef) and node.name == "main" for node in ast.walk(tree))


def _main_guard(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, ast.If) and isinstance(node.test, ast.Compare):
            values = [node.test.left, *node.test.comparators]
            if any(isinstance(value, ast.Name) and value.id == "__name__" for value in values) and any(isinstance(value, ast.Constant) and value.value == "__main__" for value in values):
                return True
    return False


def audit_tools(tools_dir: Path) -> dict[str, object]:
    """Audit an explicitly selected directory; this API may resolve directory links."""
    tools_dir = Path(tools_dir).resolve()
    issues = []
    warnings = []
    checked = []
    helpers = []
    trees = {}
    paths = {path.stem: path for path in sorted(tools_dir.glob("*.py")) if not is_link(path) and path.name != "__init__.py"} if tools_dir.is_dir() else {}
    if not tools_dir.is_dir():
        issues.append(f"Directory does not exist: {tools_dir}")
    for name, path in paths.items():
        try:
            trees[name] = ast.parse(path.read_text(encoding="utf-8-sig"), filename=path.name)
        except (OSError, UnicodeError, SyntaxError) as exc:
            issues.append(f"Invalid Python in {path.name}: {type(exc).__name__}")
    imported = set().union(*(_local_imports(tree, paths) for tree in trees.values())) if trees else set()
    for name, path in paths.items():
        tree = trees.get(name)
        if name.startswith("_") or (name in imported and tree is not None and not _has_main(tree)):
            helpers.append(path.name)
            continue
        checked.append(path.name)
        if tree is None:
            continue
        closure = {name}
        pending = [name]
        while pending:
            current = pending.pop()
            for dependency in _local_imports(trees[current], paths, used_only=True):
                if dependency in trees and dependency not in closure:
                    closure.add(dependency)
                    pending.append(dependency)
        flags = set()
        for module in closure:
            for node in ast.walk(trees[module]):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "add_argument":
                    flags.update(arg.value for arg in node.args if isinstance(arg, ast.Constant) and isinstance(arg.value, str))
        if not _has_main(tree) or not _main_guard(tree):
            issues.append(f"Missing main entry point/guard in {path.name}")
        if not {"--root", "--json"}.issubset(flags):
            issues.append(f"Missing --root/--json argument definitions in {path.name}")
        if not any(isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "parse_args" for module in closure for node in ast.walk(trees[module])):
            issues.append(f"Missing argument parsing in {path.name}")
        if not any(isinstance(node, ast.Dict) and any(isinstance(key, ast.Constant) and key.value == "status" for key in node.keys) for node in ast.walk(tree)):
            issues.append(f"Missing status report dictionary in {path.name}")
    if not checked and not issues:
        warnings.append("No standalone Python tools found")
    catalog = tools_dir / "catalog.json"
    if catalog.exists():
        try:
            if is_link(catalog):
                raise ValueError("Catalog must be a regular local file")
            data = json.loads(catalog.read_text(encoding="utf-8-sig"))
            entries = data.get("tools") if isinstance(data, dict) else None
            if not isinstance(entries, list) or not entries:
                raise ValueError("Catalog tools must be a nonempty list")
            declared = set()
            for entry in entries:
                if not isinstance(entry, dict) or not isinstance(entry.get("name"), str):
                    raise ValueError("Catalog entries require a tool name")
                filename = entry.get("entrypoint", entry["name"] + ".py")
                if filename != entry["name"] + ".py" or Path(filename).name != filename:
                    raise ValueError("Catalog entrypoint must match its local command name")
                if filename in declared:
                    raise ValueError("Catalog contains duplicate commands")
                declared.add(filename)
                if filename not in checked:
                    issues.append(f"Catalog command missing or classified as helper: {filename}")
            for filename in sorted(set(checked) - declared):
                issues.append(f"Catalog is missing command: {filename}")
        except (OSError, ValueError, TypeError) as exc:
            issues.append(f"Invalid tool catalog: {exc}")
    return {"status": "fail" if issues else "warn" if warnings else "pass", "tools_dir": str(tools_dir),
            "tools_checked": checked, "helpers_checked": helpers, "tool_count": len(checked),
            "issues": issues, "warnings": warnings}


def main() -> int:
    parser = cli_parser(__doc__)
    parser.add_argument("--tools-dir", type=Path, help="Explicit tools directory opt-in; may follow links outside --root")
    args = parser.parse_args()
    # Keep the selected path unresolved until every default-path ancestor is checked.
    root = args.root.absolute()
    tools_dir = args.tools_dir if args.tools_dir is not None else agent_area(root, "tool")
    rejected_link = args.tools_dir is None and any(is_link(path) for path in (tools_dir, *tools_dir.parents))
    if rejected_link:
        result = {"status": "fail", "tools_dir": str(tools_dir), "tools_checked": [],
                  "helpers_checked": [], "tool_count": 0, "warnings": [],
                  "issues": ["Default tools path contains a symlink/junction; select --tools-dir explicitly to opt in"]}
    else:
        result = audit_tools(tools_dir)
    result["root"] = str(root if rejected_link else root.resolve())
    return emit(result, args.json)


if __name__ == "__main__":
    raise SystemExit(main())
