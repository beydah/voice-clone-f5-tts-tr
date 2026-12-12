#!/usr/bin/env python3
"""Audit the layout of an `.agents/` folder for structural smells. Read-only.

`--root` may be the `.agents` folder itself or a project directory that contains one
(default: the folder this tool lives in).

Checks
  fail  tests/ nested under tools/ (tests belong in `.agents/tests/`)
  fail  skill folder without SKILL.md, or a singular `output/` folder (use `outputs/`)
  fail  case-duplicate files inside a role folder (RULES.toon next to rules.md)
  fail  a tool or test file name that is not snake_case, or a test not named test_*.py
  fail  a flow that is not a TOON file (flows/<name>.toon)
  warn  unknown top-level entries (known: skills, tools, tests, roles, flows, pytest.ini, docs)
  warn  missing top-level folders skills/ or tools/
  warn  single-child "wrapper" directories that could be flattened

Status: pass | warn | fail.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

KNOWN_TOP = {"skills", "tools", "tests", "roles", "flows", "docs", "pytest.ini", "agents.md", "readme.md",
             "license", ".git", ".gitignore", ".github", "__pycache__", ".pytest_cache", "conftest.py"}
SNAKE = re.compile(r"^_?[a-z0-9][a-z0-9_]*\.py$")  # a leading `_` marks an internal helper module


def resolve_agents_dir(root: Path) -> Path:
    root = Path(root).resolve()
    if (root / ".agents").is_dir():
        return root / ".agents"
    return root


def case_duplicates(names: list[str]) -> list[list[str]]:
    groups: dict[str, set[str]] = {}
    for n in names:
        groups.setdefault(n.lower(), set()).add(n)
    return [sorted(g) for g in groups.values() if len(g) > 1]


def audit(root: Path) -> dict:
    agents = resolve_agents_dir(root)
    findings: list[dict] = []

    def add(level: str, kind: str, path: Path | str, msg: str):
        rel = str(Path(path).relative_to(agents)) if isinstance(path, Path) and agents in Path(path).parents else str(path)
        findings.append({"level": level, "type": kind, "path": rel.replace("\\", "/"), "message": msg})

    if not agents.is_dir():
        return {"status": "fail", "agents_dir": str(agents), "findings": [
            {"level": "fail", "type": "missing_root", "path": str(agents), "message": "directory does not exist"}],
            "counts": {}}
    for entry in sorted(agents.iterdir()):
        if entry.name.lower() not in KNOWN_TOP:
            add("warn", "unknown_top_level", entry, "not part of the standard layout")
    for needed in ("skills", "tools"):
        if not (agents / needed).is_dir():
            add("warn", "missing_folder", needed, f"{needed}/ folder is missing")
    tools = agents / "tools"
    if (tools / "tests").is_dir():
        add("fail", "misplaced_tests", tools / "tests", "tests must live in .agents/tests/, not under tools/")
    for kind, folder in (("tool", tools), ("test", agents / "tests")):
        if folder.is_dir():
            for f in sorted(folder.glob("*.py")):
                if f.name in ("__init__.py", "conftest.py"):
                    continue
                if not SNAKE.match(f.name):
                    add("fail", "bad_name", f, f"{kind} file name must be snake_case")
                elif kind == "test" and not f.name.startswith("test_"):
                    add("fail", "bad_name", f, "test files must be named test_*.py")
    skills = agents / "skills"
    if skills.is_dir():
        for sk in sorted(p for p in skills.iterdir() if p.is_dir() and not p.name.startswith((".", "_"))):
            if not (sk / "SKILL.md").is_file():
                add("fail", "skill_without_skill_md", sk, "skill folder has no SKILL.md")
            if (sk / "output").is_dir():
                add("fail", "singular_output", sk / "output", "use outputs/ (plural)")
    roles = agents / "roles"
    if roles.is_dir():
        for role in sorted(p for p in roles.iterdir() if p.is_dir()):
            for group in case_duplicates([f.name for f in role.iterdir() if f.is_file()]):
                add("fail", "case_duplicate", role, f"case-duplicate files: {group}")
    flows = agents / "flows"
    if flows.is_dir():
        for f in sorted(p for p in flows.iterdir() if p.is_file()):
            if f.suffix.lower() != ".toon":
                add("fail", "flow_not_toon", f, "flows are TOON recipes (flows/<name>.toon); convert with tools/toon_convert.py md-flow")
    for d in sorted(p for p in agents.rglob("*") if p.is_dir() and not set(p.relative_to(agents).parts) & {"outputs", "state", "__pycache__", ".git"}):
        kids = list(d.iterdir())
        if len(kids) == 1 and kids[0].is_dir() and d.parent in (agents, skills, roles) and d.name not in KNOWN_TOP:
            add("warn", "single_child_wrapper", d, f"only contains '{kids[0].name}'; consider flattening")
    counts = {lvl: sum(1 for f in findings if f["level"] == lvl) for lvl in ("fail", "warn")}
    status = "fail" if counts["fail"] else "warn" if counts["warn"] else "pass"
    return {"status": status, "agents_dir": str(agents), "findings": findings, "counts": counts}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    res = audit(a.root)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"status: {res['status']}")
        for f in res["findings"]:
            print(f"  [{f['level']}] {f['path']}: {f['message']}")
    return 1 if res["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
