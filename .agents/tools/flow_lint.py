"""Validate flows/*.toon: required fields, step table, and references to real skills, tools, roles.

Usage:
  python tools/flow_lint.py [--root .] [--flow <name>] [--mermaid] [--json]

Checks per flow:
- decodes as TOON; `name` equals the file stem
- required keys: name, description, purpose, inputs, steps, outputs, done
- steps: unique ids, kind in {tool, script, skill, command, manual, approval}, `auto` is a boolean,
  `run` set for tool/script/command steps, auto steps never carry --apply/--write/--push
- every listed skill has skills/<name>/SKILL.md, every tool has tools/<tool>, every role has
  roles/<role>/AGENT.md; every `python tools|skills/...` path in a step exists
- related flows exist
`--mermaid` adds a generated flowchart per flow (replaces the hand-drawn diagrams of the
old Markdown flows). Read-only. JSON `status`: pass / fail.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _toon  # noqa: E402

REQUIRED = ["name", "description", "purpose", "inputs", "steps", "outputs", "done"]
KINDS = {"tool", "script", "skill", "command", "manual", "approval"}
WRITE_FLAGS = re.compile(r"--(apply|write|push|publish|delete)\b")
PATH_RE = re.compile(r"(?:python|py)\s+((?:tools|skills)/[\w./-]+\.py)")


def mermaid(flow: dict) -> str:
    lines = ["flowchart TD"]
    prev = None
    for s in flow.get("steps", []):
        label = (s.get("text") or s.get("run") or s["id"]).replace('"', "'")[:60]
        shape = f'{s["id"]}{{"{label}"}}' if s.get("kind") == "approval" else f'{s["id"]}["{s.get("kind")}: {label}"]'
        lines.append(f"  {shape}")
        if prev:
            lines.append(f"  {prev} --> {s['id']}")
        prev = s["id"]
    return "\n".join(lines)


def lint_flow(path: Path, root: Path, names: set[str]) -> list[str]:
    errs: list[str] = []
    try:
        f = _toon.load(path)
    except _toon.ToonError as e:
        return [f"TOON decode error: {e}"]
    if not isinstance(f, dict):
        return ["root must be an object"]
    for k in REQUIRED:
        if k not in f or f[k] in ("", [], {}):
            errs.append(f"missing or empty `{k}`")
    if f.get("name") and f["name"] != path.stem:
        errs.append(f"name {f['name']!r} != file stem {path.stem!r}")
    for s in f.get("skills", []):
        if not (root / "skills" / s / "SKILL.md").exists():
            errs.append(f"unknown skill {s!r}")
    for t in f.get("tools", []):
        if not (root / "tools" / t).exists():
            errs.append(f"unknown tool {t!r}")
    for r in f.get("roles", []):
        if not (root / "roles" / r / "AGENT.md").exists():
            errs.append(f"unknown role {r!r}")
    ids = set()
    for i, s in enumerate(f.get("steps", []), 1):
        if not isinstance(s, dict):
            errs.append(f"step {i} is not an object")
            continue
        sid = str(s.get("id", ""))
        if not sid or sid in ids:
            errs.append(f"step {i}: missing or duplicate id {sid!r}")
        ids.add(sid)
        kind, run = s.get("kind"), s.get("run") or ""
        if kind not in KINDS:
            errs.append(f"step {sid}: kind {kind!r} not in {sorted(KINDS)}")
        if not isinstance(s.get("auto"), bool):
            errs.append(f"step {sid}: auto must be true/false")
        if kind in ("tool", "script", "command") and not run:
            errs.append(f"step {sid}: {kind} step needs `run`")
        if s.get("auto") and WRITE_FLAGS.search(run):
            errs.append(f"step {sid}: auto step must not write ({WRITE_FLAGS.search(run).group(0)})")
        for p in PATH_RE.findall(run):
            if not (root / p).exists():
                errs.append(f"step {sid}: path {p} does not exist")
    for r in f.get("related", []):
        name = r.get("flow") if isinstance(r, dict) else r
        if name not in names:
            errs.append(f"related flow {name!r} not found")
    return errs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    ap.add_argument("--flow")
    ap.add_argument("--mermaid", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    root = Path(a.root)
    files = sorted((root / "flows").glob("*.toon"))
    names = {p.stem for p in files}
    legacy = sorted(p.name for p in (root / "flows").glob("*.md"))
    if a.flow:
        files = [p for p in files if p.stem == a.flow]
    res = {"status": "pass", "flows": [], "legacy_md": legacy}
    if legacy:
        res["status"] = "fail"
    if a.flow and not files:
        res = {"status": "fail", "message": f"flow {a.flow!r} not found"}
    for p in files:
        errs = lint_flow(p, root, names)
        item = {"flow": p.stem, "ok": not errs, "errors": errs}
        if a.mermaid and not errs:
            item["mermaid"] = mermaid(_toon.load(p))
        res["flows"].append(item)
        if errs:
            res["status"] = "fail"
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        for it in res.get("flows", []):
            print(("ok   " if it["ok"] else "FAIL ") + it["flow"] + "".join(f"\n  - {e}" for e in it["errors"]))
            if it.get("mermaid"):
                print(it["mermaid"])
        for m in legacy:
            print(f"FAIL legacy Markdown flow {m}: convert with tools/toon_convert.py md-flow")
        print(res["status"])
    return 0 if res["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
