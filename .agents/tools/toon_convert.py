"""Convert between TOON, JSON and the kit's legacy Markdown flow/role files.

Usage:
  python tools/toon_convert.py to-json <file.toon> [--json]
  python tools/toon_convert.py to-toon <file.json> [--out <file.toon>] [--json]
  python tools/toon_convert.py md-flow <flows/name.md> [--out <flows/name.toon>] [--json]
  python tools/toon_convert.py md-role <roles/NN_x/RULES.md> [--out ...] [--json]
  python tools/toon_convert.py check <file.toon> [...] [--json]   # decode + round-trip

Read-only unless --out is given. JSON output always has `status` (ok / error).
md-flow and md-role parse the kit's own Markdown layout (frontmatter + fixed `##` sections);
they are migration helpers for projects that still carry .md flows and role files.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _toon  # noqa: E402

FLOW_SECTIONS = {
    "purpose": "purpose", "when to use / not use": "when", "inputs": "inputs", "flow": "diagram",
    "steps": "steps", "failure handling": "failure", "outputs": "outputs", "done criteria": "done",
    "related flows": "related",
}
CMD_RE = re.compile(r"`((?:python|py|git|npx|npm|node|bash|pwsh)\s[^`]+)`")


def _frontmatter(text: str) -> tuple[dict, str]:
    fm: dict = {}
    if not text.startswith("---"):
        return fm, text
    end = text.index("\n---", 3)
    for line in text[3:end].strip().splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            fm[k.strip()] = [x.strip().strip("\"'") for x in v[1:-1].split(",") if x.strip()]
        else:
            fm[k.strip()] = v.strip("\"'")
    return fm, text[end + 4 :]


def _sections(body: str) -> tuple[str, dict[str, str]]:
    parts = re.split(r"^## +(.+)$", body, flags=re.M)
    intro = re.sub(r"^# .*$", "", parts[0], flags=re.M).strip()
    secs = {}
    for i in range(1, len(parts), 2):
        secs[parts[i].strip().lower()] = parts[i + 1].strip()
    return intro, secs


def _bullets(block: str) -> list[str]:
    items: list[str] = []
    for line in block.splitlines():
        m = re.match(r"^\s*[-*]\s+(?:\[[ x]\]\s+)?(.*)$", line)
        if m and not line.startswith("   "):
            items.append(m.group(1).strip())
        elif items and line.strip() and not line.lstrip().startswith(("```", "#")):
            items[-1] += " " + line.strip()
    return items


def _join(lines: list[str]) -> str:
    return re.sub(r"\s+", " ", " ".join(l.strip() for l in lines)).strip()


def _kind(text: str, run: str) -> str:
    low = text.lower()
    if run.startswith(("python tools/", "py tools/")):
        return "tool"
    if run.startswith(("python skills/", "py skills/")):
        return "script"
    if run:
        return "command"
    if re.search(r"\b(approv|ask the user|user confirms?|confirm with)", low):
        return "approval"
    if "skill `" in low or re.search(r"\binvoke (the )?skill\b|\brun (the )?skill\b|/[a-z-]+ ", low):
        return "skill"
    return "manual"


def _steps(block: str) -> list[dict]:
    raw: list[list[str]] = []
    for line in block.splitlines():
        if re.match(r"^\d+\.\s", line):
            raw.append([re.sub(r"^\d+\.\s+", "", line)])
        elif raw and line.strip():
            raw[-1].append(line)
    rows: list[dict] = []
    for n, lines in enumerate(raw, 1):
        text = _join(lines)
        cmds = CMD_RE.findall(" ".join(lines))
        clean = text
        if cmds:
            clean = CMD_RE.sub("\x00", text)
            clean = re.sub(r"\s*[-:]?\s*\x00", "", clean)
            clean = re.sub(r"\s+([.,;)])", r"\1", clean).replace("( ", "(").strip(" :-")
        if not cmds:
            rows.append({"id": f"s{n}", "kind": _kind(text, ""), "auto": False, "text": text, "run": ""})
            continue
        for j, c in enumerate(cmds):
            c = re.sub(r"\s+", " ", c).strip()
            writes = bool(re.search(r"--(apply|write|push|publish)\b", c))
            kind = _kind(clean, c)
            rows.append({"id": f"s{n}" if len(cmds) == 1 else f"s{n}{'abcdefghij'[j]}", "kind": kind,
                         "auto": kind in ("tool", "script") and not writes,
                         "text": clean if j == 0 else f"(cont. step {n})", "run": c})
    return rows


def md_flow(path: Path) -> dict:
    fm, body = _frontmatter(path.read_text(encoding="utf-8"))
    intro, secs = _sections(body)
    sec = {FLOW_SECTIONS.get(k, k): v for k, v in secs.items()}
    use, avoid, cur = [], [], None
    for line in sec.get("when", "").splitlines():
        s = line.strip().lower()
        if s.startswith("use:"):
            cur = use
        elif s.startswith("do not use"):
            cur = avoid
        elif cur is not None and re.match(r"^\s*-\s", line):
            cur.append(line.strip()[2:].strip())
        elif cur is not None and cur and line.strip():
            cur[-1] += " " + line.strip()
    related = []
    for b in _bullets(sec.get("related", "")):
        m = re.match(r"`([^`]+)`\s*[-–:]\s*(.*)", b)
        related.append({"flow": m.group(1), "why": m.group(2)} if m else {"flow": b, "why": ""})
    out = {
        "name": fm.get("name", path.stem),
        "version": 1,
        "description": fm.get("description", ""),
        "est_time": fm.get("est_time", ""),
        "skills": fm.get("skills", []),
        "tools": fm.get("tools", []),
        "roles": fm.get("roles", []),
        "note": _join(intro.splitlines()),
        "purpose": _join(sec.get("purpose", "").splitlines()),
        "use_when": use,
        "avoid_when": avoid,
        "inputs": _bullets(sec.get("inputs", "")),
        "steps": _steps(sec.get("steps", "")),
        "failure": _bullets(sec.get("failure", "")),
        "outputs": _bullets(sec.get("outputs", "")),
        "done": _bullets(sec.get("done", "")),
        "related": related,
    }
    return out


def md_role(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    role = path.parent.name
    kind = path.stem.upper().replace("-ARCHIVE", "_ARCHIVE")
    title = re.search(r"^# (.*)$", text, re.M)
    if kind == "RULES":
        rules = [{"id": f"R{i:02d}", "added": "", "rule": r} for i, r in enumerate(_bullets(text), 1)]
        return {"role": role, "file": "rules", "note": "New user rules are appended with the date and apply immediately.", "rules": rules}
    if kind == "TASKS":
        tasks, status = [], "open"
        for line in text.splitlines():
            h = re.match(r"^##\s+(.*)$", line)
            if h:
                status = {"in progress": "doing", "open": "open", "done": "done"}.get(h.group(1).strip().lower(), "open")
                continue
            m = re.match(r"^\s*-\s+(?:\[([ x])\]\s+)?(.*)$", line)
            if m and m.group(2).strip() and m.group(2).strip() != "(none)":
                t = m.group(2).strip()
                d = re.search(r"\((\d{4}-\d{2}-\d{2})\)\s*$", t)
                tasks.append({"id": f"T{len(tasks) + 1:02d}", "status": "done" if m.group(1) == "x" else status,
                              "title": re.sub(r"\s*\(\d{4}-\d{2}-\d{2}\)\s*$", "", t), "done_at": d.group(1) if d else ""})
        return {"role": role, "file": "tasks", "statuses": ["open", "doing", "done", "dropped"], "tasks": tasks}
    if kind == "MEMORY":
        entries = []
        for m in re.finditer(r"^## (\d{4}-\d{2}-\d{2}) - (.*?)\n(.*?)(?=^## |\Z)", text, re.M | re.S):
            body = m.group(3)
            def field(name):
                f = re.search(rf"-\s*{name}:\s*(.*)", body)
                return f.group(1).strip() if f else ""
            entries.append({"date": m.group(1), "title": m.group(2).strip(), "fact": field("Decision or fact"),
                            "why": field("Why"), "follow_up": field("Follow-up")})
        return {"role": role, "file": "memory", "rule": "Append-only: add entries at the end; never edit or delete existing ones.", "entries": entries}
    if kind == "KNOWLEDGE":
        facts, todo = [], []
        sec = None
        for line in text.splitlines():
            h = re.match(r"^##\s+(.*)$", line)
            if h:
                sec = h.group(1).strip().lower()
                continue
            m = re.match(r"^\s*-\s+(.*)$", line)
            if not m:
                continue
            if sec and "fill" in sec:
                todo.append(m.group(1).strip())
            else:
                facts.append({"topic": sec or "general", "fact": m.group(1).strip(), "updated": ""})
        return {"role": role, "file": "knowledge", "to_fill": todo, "facts": facts}
    if kind in ("PLAN", "PLAN_ARCHIVE"):
        intro, secs = _sections(text)
        return {"role": role, "file": kind.lower(), "goal": _join(intro.splitlines()),
                "sections": [{"title": k, "items": _bullets(v)} for k, v in secs.items()]}
    raise SystemExit(f"unsupported role file {path.name}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["to-json", "to-toon", "md-flow", "md-role", "check"])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    res: dict = {"status": "ok", "mode": a.mode, "files": []}
    try:
        for f in a.files:
            p = Path(f)
            if a.mode == "check":
                v = _toon.load(p)
                ok = _toon.loads(_toon.dumps(v)) == v
                res["files"].append({"file": f, "ok": ok})
                if not ok:
                    res["status"] = "error"
                continue
            if a.mode == "to-json":
                data, text = _toon.load(p), None
                text = json.dumps(data, ensure_ascii=False, indent=2)
            elif a.mode == "to-toon":
                data = json.loads(p.read_text(encoding="utf-8"))
                text = _toon.dumps(data)
            elif a.mode == "md-flow":
                data = md_flow(p)
                text = _toon.dumps(data)
            else:
                data = md_role(p)
                text = _toon.dumps(data)
            if a.out:
                Path(a.out).write_text(text + "\n", encoding="utf-8")
                res["files"].append({"file": f, "out": a.out})
            elif not a.json:
                print(text)
            else:
                res["files"].append({"file": f, "text": text})
    except (_toon.ToonError, OSError, ValueError) as e:
        res = {"status": "error", "message": str(e)}
    if a.json:
        print(json.dumps(res, ensure_ascii=False))
    elif res["status"] != "ok":
        print(res.get("message", res), file=sys.stderr)
    return 0 if res["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
