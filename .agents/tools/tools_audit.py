#!/usr/bin/env python3
"""Statically audit the Python tools (and their tests) of an `.agents/` folder. Read-only.

Nothing is imported or executed; files are parsed with `ast`. For every `tools/*.py` it checks
the tool contract:
  fail  file does not parse
  fail  no module docstring, no `main()` function, or no `if __name__ == "__main__"` guard
  fail  argparse is not used, or no `--json` flag is defined
  fail  no dict literal with a "status" key (every tool must report a status)
  fail  hard-coded absolute local paths (drive letters, /home/<user>, /Users/<user>)
  warn  the tool writes files (write_text / open(..., "w") / shutil copy/move) without any
        opt-in flag (`--apply`, `--install-global`, `--out`, `--write`)
  warn  no matching `tests/test_<tool>.py`
and for every `tests/test_*.py`:
  fail  not marked static or live (`pytest.mark.static` / `pytest.mark.live`)
With `--skills-dir DIR` it also audits every skill's own `tests/test_*.py` (same marker rule;
skill tests are collected by the root pytest.ini, `testpaths = tests skills`).
`--max-tools N` (default 0 = unlimited) fails when there are more tools than allowed.
Status: pass | warn | fail.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

ABS_PATH = re.compile(r"""["'](?:[A-Za-z]:(?:\\{1,2}|/)[A-Za-z0-9_][^"']*|/home/[a-z][^"']*|/Users/[A-Za-z][^"']*)["']""")
OPT_IN = ("--apply", "--install-global", "--out", "--write")


def _find(tree: ast.AST, pred) -> bool:
    return any(pred(n) for n in ast.walk(tree))


def _str_consts(tree: ast.AST) -> list[str]:
    return [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)]


def audit_tool(path: Path, tests_dir: Path | None) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    src = path.read_text(encoding="utf-8-sig", errors="replace")
    try:
        tree = ast.parse(src, filename=path.name)
    except SyntaxError as exc:
        return [("fail", f"does not parse: {exc.msg} (line {exc.lineno})")]
    if not ast.get_docstring(tree):
        out.append(("fail", "missing module docstring"))
    if not _find(tree, lambda n: isinstance(n, ast.FunctionDef) and n.name == "main"):
        out.append(("fail", "missing main()"))

    def guard(n):
        if isinstance(n, ast.If) and isinstance(n.test, ast.Compare):
            parts = [n.test.left, *n.test.comparators]
            return (any(isinstance(p, ast.Name) and p.id == "__name__" for p in parts)
                    and any(isinstance(p, ast.Constant) and p.value == "__main__" for p in parts))
        return False
    if not _find(tree, guard):
        out.append(("fail", 'missing if __name__ == "__main__" guard'))
    if not _find(tree, lambda n: isinstance(n, ast.Attribute) and n.attr == "ArgumentParser") and "argparse" not in src:
        out.append(("fail", "argparse not used"))
    flags = set()
    for call in ast.walk(tree):
        if isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and call.func.attr == "add_argument":
            flags.update(a.value for a in call.args if isinstance(a, ast.Constant) and isinstance(a.value, str))
    if "--json" not in flags:
        out.append(("fail", "no --json flag"))
    if not _find(tree, lambda n: isinstance(n, ast.Dict) and any(isinstance(k, ast.Constant) and k.value == "status" for k in n.keys)):
        out.append(("fail", 'no dict with a "status" key'))
    for lineno, line in enumerate(src.splitlines(), 1):
        if ABS_PATH.search(line) and "audit-ignore" not in line:
            out.append(("fail", f"hard-coded absolute path on line {lineno}"))
    writes = _find(tree, lambda n: isinstance(n, ast.Attribute) and n.attr in ("write_text", "write_bytes", "copyfile", "copy2", "move", "rmtree", "unlink")) \
        or _find(tree, lambda n: isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "open"
                 and len(n.args) > 1 and isinstance(n.args[1], ast.Constant) and "w" in str(n.args[1].value))
    if writes and not any(f in flags for f in OPT_IN):
        out.append(("warn", "writes files without an opt-in flag (read-only by default expected)"))
    if tests_dir is not None and not (tests_dir / f"test_{path.stem}.py").is_file():
        out.append(("warn", f"no tests/test_{path.stem}.py"))
    return out


def audit_test(path: Path) -> list[tuple[str, str]]:
    src = path.read_text(encoding="utf-8-sig", errors="replace")
    if not re.search(r"pytest\.mark\.(static|live)|pytestmark\s*=", src):
        return [("fail", "no pytest.mark.static / pytest.mark.live marker")]
    return []


def audit(tools_dir: Path, tests_dir: Path | None = None, max_tools: int = 0,
          skills_dir: Path | None = None) -> dict:
    tools_dir = Path(tools_dir).resolve()
    if tests_dir is None:
        tests_dir = tools_dir.parent / "tests"
    tests_dir = Path(tests_dir)
    issues, warnings = [], []
    # `_name.py` files are internal helper modules (e.g. the TOON codec), not CLI tools.
    tools = sorted(p for p in tools_dir.glob("*.py") if not p.name.startswith("_")) if tools_dir.is_dir() else []
    if not tools_dir.is_dir():
        issues.append(f"tools directory missing: {tools_dir}")
    elif not tools:
        warnings.append("no tools found")
    for t in tools:
        for level, msg in audit_tool(t, tests_dir if tests_dir.is_dir() else None):
            (issues if level == "fail" else warnings).append(f"{t.name}: {msg}")
    tests = sorted(tests_dir.glob("test_*.py")) if tests_dir.is_dir() else []
    for t in tests:
        for level, msg in audit_test(t):
            (issues if level == "fail" else warnings).append(f"{t.name}: {msg}")
    skill_tests = sorted(Path(skills_dir).glob("*/tests/test_*.py")) if skills_dir else []
    for t in skill_tests:
        for level, msg in audit_test(t):
            label = f"{t.parents[1].name}/tests/{t.name}"
            (issues if level == "fail" else warnings).append(f"{label}: {msg}")
    if max_tools and len(tools) > max_tools:
        issues.append(f"{len(tools)} tools exceed the limit of {max_tools}")
    return {"status": "fail" if issues else "warn" if warnings else "pass", "tools_dir": str(tools_dir),
            "tool_count": len(tools), "test_count": len(tests), "skill_test_count": len(skill_tests), "tools": [t.name for t in tools],
            "issues": issues, "warnings": warnings}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tools-dir", type=Path, default=Path(__file__).resolve().parent)
    ap.add_argument("--tests-dir", type=Path, help="default: ../tests next to the tools directory")
    ap.add_argument("--skills-dir", type=Path, help="also audit skills/*/tests/test_*.py markers")
    ap.add_argument("--max-tools", type=int, default=0)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    res = audit(a.tools_dir, a.tests_dir, a.max_tools, a.skills_dir)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"status: {res['status']} ({res['tool_count']} tools, {res['test_count']} tests)")
        for m in res["issues"] + res["warnings"]:
            print(f"  - {m}")
    return 1 if res["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
