#!/usr/bin/env python3
"""Audit role folders (`roles/<NN_role-name>/`) against the role contract. Read-only.

Contract
  * folder name matches `NN_kebab-name` (e.g. 01_product-manager)
  * required files: AGENT.md (Markdown) and RULES.toon, KNOWLEDGE.toon, MEMORY.toon, TASKS.toon
    (TOON, https://toonformat.dev); every .toon file must decode
  * PLAN.toon / PLAN-archive.toon are retired and fail: plans live in the plan-loop skill's
    outputs (`.agents/skills/plan-loop/outputs/`); anything else is reported as an extra (warn)
  * legacy Markdown role files (RULES.md, KNOWLEDGE.md, MEMORY.md, TASKS.md, PLAN.md) fail:
    convert them with `tools/toon_convert.py md-role`
  * forbidden legacy files: README.md, HOBBY.md, ENVIRONMENT.md, RESEARCH.md
  * RULES.toon has a non-empty `rules` table with unique ids
  * TASKS.toon `tasks` rows use a status from `statuses` (default open/doing/done/dropped)
  * MEMORY.toon is append-only: `entries` dates must not go backwards in time (warn)

`--root` may be the `.agents` folder, a project containing `.agents/`, or the `roles/` folder.
Status: pass | warn | fail.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _toon  # noqa: E402

REQUIRED = ("AGENT.md", "RULES.toon", "KNOWLEDGE.toon", "MEMORY.toon", "TASKS.toon")
RETIRED = ("plan.toon", "plan-archive.toon")
LEGACY_MD = ("rules.md", "knowledge.md", "memory.md", "tasks.md", "plan.md", "plan-archive.md")
STATUSES = ["open", "doing", "done", "dropped"]
FORBIDDEN = ("readme.md", "hobby.md", "environment.md", "research.md")
PLAN_HOME = ".agents/skills/plan-loop/outputs/"
NAME = re.compile(r"^\d{2}_[a-z0-9]+(-[a-z0-9]+)*$")


def roles_dir(root: Path) -> Path:
    root = Path(root).resolve()
    for cand in (root / ".agents" / "roles", root / "roles"):
        if cand.is_dir():
            return cand
    return root


def audit_role(role: Path) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    if not NAME.match(role.name):
        out.append(("warn", f"folder name '{role.name}' is not NN_kebab-name"))
    files = {f.name.lower(): f.name for f in role.iterdir() if f.is_file()}
    for req in REQUIRED:
        f = role / req
        if not f.is_file():
            out.append(("fail", f"missing {req}"))
        elif not f.read_text(encoding="utf-8", errors="replace").strip():
            out.append(("fail", f"empty {req}"))
    for low in FORBIDDEN:
        if low in files:
            out.append(("fail", f"forbidden legacy file {files[low]}"))
    for low in LEGACY_MD:
        if low in files:
            out.append(("fail", f"legacy Markdown role file {files[low]}: convert with tools/toon_convert.py md-role"))
    for low in RETIRED:
        if low in files:
            out.append(("fail", f"retired role file {files[low]}: plans live in {PLAN_HOME}"))
    for name in files.values():
        if name not in REQUIRED and name.lower() not in FORBIDDEN + LEGACY_MD + RETIRED:
            out.append(("warn", f"extra file {name}"))
    data = {}
    for name in REQUIRED[1:]:
        f = role / name
        if f.is_file() and f.read_text(encoding="utf-8", errors="replace").strip():
            try:
                data[name] = _toon.load(f)
            except _toon.ToonError as e:
                out.append(("fail", f"{name} is not valid TOON: {e}"))
    rules = data.get("RULES.toon")
    if rules is not None:
        rows = rules.get("rules") if isinstance(rules, dict) else None
        if not rows:
            out.append(("warn", "RULES.toon has no rules"))
        else:
            ids = [r.get("id") for r in rows if isinstance(r, dict)]
            if len(ids) != len(set(ids)) or None in ids:
                out.append(("fail", "RULES.toon rule ids must be present and unique"))
    tasks = data.get("TASKS.toon")
    if isinstance(tasks, dict):
        allowed = tasks.get("statuses") or STATUSES
        for r in tasks.get("tasks", []):
            if isinstance(r, dict) and r.get("status") not in allowed:
                out.append(("fail", f"TASKS.toon task {r.get('id')} has unknown status {r.get('status')!r}"))
    mem = data.get("MEMORY.toon")
    if isinstance(mem, dict):
        dates = [str(e.get("date", "")) for e in mem.get("entries", []) if isinstance(e, dict)]
        if dates != sorted(dates):
            out.append(("warn", "MEMORY.toon entries are not chronological (append-only log)"))
    return out


def audit(root: Path) -> dict:
    rd = roles_dir(root)
    roles = sorted(p for p in rd.iterdir() if p.is_dir() and not p.name.startswith((".", "_"))) if rd.is_dir() else []
    issues, warnings, checked = [], [], []
    if not rd.is_dir():
        issues.append(f"roles directory missing: {rd}")
    elif not roles:
        warnings.append("no role folders found")
    for role in roles:
        checked.append(role.name)
        for level, msg in audit_role(role):
            (issues if level == "fail" else warnings).append(f"{role.name}: {msg}")
    return {"status": "fail" if issues else "warn" if warnings else "pass", "roles_dir": str(rd),
            "checked_roles": checked, "count": len(checked), "issues": issues, "warnings": warnings}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    res = audit(a.root)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"status: {res['status']} ({res['count']} roles)")
        for m in res["issues"] + res["warnings"]:
            print(f"  - {m}")
    return 1 if res["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
