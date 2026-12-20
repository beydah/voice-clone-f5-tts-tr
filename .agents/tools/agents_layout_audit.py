#!/usr/bin/env python3
"""Audit the layout of an `.agents/` folder for structural smells. Read-only.

`--root` may be the `.agents` folder itself or a project directory that contains one
(default: the folder this tool lives in).

Checks
  fail  tests/ nested under tools/ (tests belong in `.agents/tests/`)
  fail  skill folder without SKILL.md, or a singular `output/` folder (use `outputs/`)
  fail  a skill `state/` folder (retired: runtime data lives in the skill's outputs/)
  warn  a skill without its own tests/ folder (5 test_<script>.py files; see skill_lint.py)
  fail  case-duplicate files inside a role folder (RULES.toon next to rules.md)
  fail  a tool or test file name that is not snake_case, or a test not named test_*.py
  fail  a flow that is not a TOON file (flows/<name>.toon)
  warn  unknown top-level entries (known: skills, tools, tests, roles, flows, pytest.ini, docs)
  warn  missing top-level folders skills/ or tools/
  warn  single-child "wrapper" directories that could be flattened

With `--consumer` (a project's `.agents/`, not the kit) the size contract is checked too (fail):
  exactly 5 flows and exactly 5 roles; skills, tools (*.py, `_helpers` excluded) and tests
  (test_*.py) each a multiple of 5; tools/ and tests/ hold at most 25 files each (every file
  counts, helpers and conftest included); tests/ holds only Python (no js/, node or fixture folders
  beside conftest.py and pytest.ini); no `data/` folder (project data lives in the skill's outputs/).

Status: pass | warn | fail.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

KNOWN_TOP = {"skills", "tools", "tests", "roles", "flows", "docs", "dist", "pytest.ini", "agents.md", "readme.md",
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


def audit(root: Path, consumer: bool = False) -> dict:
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
            if (sk / "state").exists():
                add("fail", "skill_state_folder", sk / "state", "state/ is retired; move its data into outputs/")
            if (sk / "SKILL.md").is_file() and not (sk / "tests").is_dir():
                add("warn", "skill_without_tests", sk, "skill has no tests/ folder")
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
    for d in sorted(p for p in agents.rglob("*") if p.is_dir() and not set(p.relative_to(agents).parts) & {"outputs", "state", "tests", "__pycache__", ".git"}):
        kids = list(d.iterdir())
        if len(kids) == 1 and kids[0].is_dir() and d.parent in (agents, skills, roles) and d.name not in KNOWN_TOP:
            add("warn", "single_child_wrapper", d, f"only contains '{kids[0].name}'; consider flattening")
    if consumer:
        n_flows = len(list(flows.glob("*.toon"))) if flows.is_dir() else 0
        n_roles = len([p for p in roles.iterdir() if p.is_dir()]) if roles.is_dir() else 0
        n_skills = len([p for p in skills.iterdir() if p.is_dir() and not p.name.startswith((".", "_"))]) if skills.is_dir() else 0
        n_tools = len([p for p in tools.glob("*.py") if not p.name.startswith("_")]) if tools.is_dir() else 0
        tests = agents / "tests"
        n_tests = len(list(tests.glob("test_*.py"))) if tests.is_dir() else 0
        for label, n, exact in (("flows", n_flows, 5), ("roles", n_roles, 5)):
            if n != exact:
                add("fail", "size_contract", label, f"{n} {label}; exactly {exact} required")
        for label, n in (("skills", n_skills), ("tools", n_tools), ("tests", n_tests)):
            if n == 0 or n % 5:
                add("fail", "size_contract", label, f"{n} {label}; must be a non-zero multiple of 5")
        for label, folder in (("tools", tools), ("tests", tests)):
            if folder.is_dir():
                n_files = sum(1 for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts
                              and ".pytest_cache" not in p.parts)
                if n_files > 25:
                    add("fail", "size_contract", label, f"{label}/ holds {n_files} files; at most 25")
        if tests.is_dir():
            for e in tests.iterdir():
                if e.name in ("__pycache__", "conftest.py", "pytest.ini", "__init__.py"):
                    continue
                if e.is_dir() or e.suffix != ".py":
                    add("fail", "non_python_test", e, "tests/ holds only Python test files")
        if (agents / "data").exists():
            add("fail", "data_folder", agents / "data", "move project data into skills/<name>/outputs/")
    counts = {lvl: sum(1 for f in findings if f["level"] == lvl) for lvl in ("fail", "warn")}
    status = "fail" if counts["fail"] else "warn" if counts["warn"] else "pass"
    return {"status": status, "agents_dir": str(agents), "findings": findings, "counts": counts}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--consumer", action="store_true", help="also check the project size contract (5 flows, 5 roles, x5 counts)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    res = audit(a.root, a.consumer)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"status: {res['status']}")
        for f in res["findings"]:
            print(f"  [{f['level']}] {f['path']}: {f['message']}")
    return 1 if res["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
