#!/usr/bin/env python3
"""Check every skill folder against the kit's skill contract. Read-only.

Per skill (`skills/<name>/`):
  frontmatter     SKILL.md starts with YAML frontmatter holding `name` (== folder) and `description`
  layout          the five subfolders exist: references, scripts, templates, outputs, state
  file-limit      references/, scripts/, templates/ hold at most `--max-files` files each
                  (recursive, `.gitkeep` not counted; a vendored subfolder marked with a `.vendored`
                  file counts as one item)
  outputs-clean   warn when outputs/ or state/ hold more than `.gitkeep` (kit only; they are gitignored)
  stray-file      no top-level files besides SKILL.md (and LOCAL.md in a project)
  file-map        every `references/...`, `scripts/...`, `templates/...` path named in SKILL.md exists
  intake          generator skills (`*-gen`) describe an intake of exactly five questions

`--project` relaxes `outputs-clean` (projects keep real outputs) and requires a LOCAL.md in every
skill folder instead. Status: pass | warn | fail (fail on any error-level finding).

Usage: python tools/skill_lint.py [--skills-dir DIR] [--project] [--max-files 5] [--json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SUBDIRS = ("references", "scripts", "templates", "outputs", "state")
LIMITED = ("references", "scripts", "templates")
IGNORED = {".gitkeep", "__pycache__", ".pytest_cache"}
PATH_RX = re.compile(r"(?<![\w/.-])((?:references|scripts|templates)/[\w./-]+\.\w+)")
INTAKE_RX = re.compile(r"intake", re.I)
QUESTION_RX = re.compile(r"^\s*(?:\d+[.)]\s|[-*]\s*\*\*Q?\d|\|\s*Q?\d+\s*\|)", re.M)


def frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end < 0:
        return {}
    out = {}
    for line in text[3:end].splitlines():
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            out[m.group(1)] = m.group(2).strip().strip('"\'')
    return out


def files_in(d: Path) -> list[Path]:
    if not d.is_dir():
        return []
    return [p for p in d.rglob("*") if p.is_file() and not (set(p.parts) & IGNORED)]


def count_items(d: Path) -> int:
    """Files under d; a subfolder holding a `.vendored` marker counts as a single item."""
    if not d.is_dir():
        return 0
    vendored = [p.parent for p in d.rglob(".vendored")]
    n = len(vendored)
    for p in files_in(d):
        if not any(v in p.parents for v in vendored):
            n += 1
    return n


def intake_questions(text: str) -> int:
    """Number of numbered items in the first section whose heading mentions 'intake'."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.lstrip().startswith("#") and INTAKE_RX.search(line):
            level = len(line) - len(line.lstrip("#"))
            body = []
            for nxt in lines[i + 1:]:
                if nxt.lstrip().startswith("#") and len(nxt) - len(nxt.lstrip("#")) <= level:
                    break
                body.append(nxt)
            return len(QUESTION_RX.findall("\n".join(body)))
    return 0


def lint_skill(d: Path, max_files: int, project: bool) -> list[dict]:
    name, out = d.name, []

    def add(level, rule, detail):
        out.append({"level": level, "skill": name, "rule": rule, "detail": detail})

    md = d / "SKILL.md"
    if not md.is_file():
        add("fail", "frontmatter", "SKILL.md missing")
        return out
    text = md.read_text(encoding="utf-8", errors="replace")
    fm = frontmatter(text)
    if fm.get("name") != name:
        add("fail", "frontmatter", f"name {fm.get('name')!r} != folder {name!r}")
    if not fm.get("description"):
        add("fail", "frontmatter", "description missing")
    for sub in SUBDIRS:
        if not (d / sub).is_dir():
            add("fail", "layout", f"{sub}/ missing")
    for sub in LIMITED:
        n = count_items(d / sub)
        if n > max_files:
            add("fail", "file-limit", f"{sub}/ has {n} files (max {max_files})")
    if not project:
        for sub in ("outputs", "state"):
            extra = files_in(d / sub)
            if extra:
                add("warn", "outputs-clean", f"{sub}/ holds {len(extra)} local file(s)")
    allowed_top = {"SKILL.md", "LOCAL.md"} if project else {"SKILL.md"}
    for p in d.iterdir():
        if p.is_file() and p.name not in allowed_top and p.name not in IGNORED:
            add("warn", "stray-file", p.name)
    if project and not (d / "LOCAL.md").is_file():
        add("fail", "local-md", "LOCAL.md missing")
    for rel in sorted(set(PATH_RX.findall(text))):
        if "<" in rel or "*" in rel:
            continue
        if not (d / rel).exists():
            add("warn", "file-map", f"SKILL.md names missing {rel}")
    if name.endswith("-gen"):
        n = intake_questions(text)
        if n != 5:
            add("fail", "intake", f"intake section lists {n} questions (need 5)")
    return out


def run(skills_dir: Path, max_files: int = 5, project: bool = False) -> dict:
    skills_dir = Path(skills_dir)
    if not skills_dir.is_dir():
        return {"status": "fail", "skills_dir": str(skills_dir), "skills": 0, "findings": [],
                "issues": [f"not a directory: {skills_dir}"]}
    findings: list[dict] = []
    dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith((".", "_")))
    for d in dirs:
        findings += lint_skill(d, max_files, project)
    fails = sum(f["level"] == "fail" for f in findings)
    warns = len(findings) - fails
    return {"status": "fail" if fails else "warn" if warns else "pass", "skills_dir": str(skills_dir),
            "skills": len(dirs), "findings": findings, "issues": []}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--skills-dir", type=Path, default=REPO / "skills", help="folder holding skill folders")
    ap.add_argument("--project", action="store_true", help="project mode: outputs allowed, LOCAL.md required")
    ap.add_argument("--max-files", type=int, default=5, help="file limit for references/scripts/templates")
    ap.add_argument("--json", action="store_true", help="print JSON")
    a = ap.parse_args(argv)
    res = run(a.skills_dir, a.max_files, a.project)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"{res['status']}: {res['skills']} skill(s), {len(res['findings'])} finding(s)")
        for f in res["findings"]:
            print(f"  {f['level']:4} {f['skill']}: {f['rule']}: {f['detail']}")
    return 1 if res["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
