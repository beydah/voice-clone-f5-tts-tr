#!/usr/bin/env python3
"""Check every skill folder against the kit's skill contract. Read-only.

Skill folder contract (`skills/<name>/`):
  frontmatter     SKILL.md starts with YAML frontmatter holding `name` (== folder) and `description`
  layout          the five subfolders exist: references, scripts, templates, tests, outputs
  no-state        a `state/` folder fails: runtime data lives in outputs/
  count           references/, templates/, scripts/ and tests/ hold exactly `--count` (5) items each
                  (recursive, `.gitkeep`/caches not counted; a vendored subfolder marked with a
                  `.vendored` file counts as one item)
  one-extension   all files in references/ share one extension, and so do all files in templates/
  references-toon references/ should be `.toon` (warn otherwise)
  scripts-py      scripts/ items are `.py` files (vendored folders excepted)
  tests-name      tests/ files are `test_<name>.py`, each marked `pytest.mark.static` or `live`;
                  warn when `<name>` matches no script stem
  outputs-clean   warn when outputs/ holds more than `.gitkeep` (kit only; it is gitignored)
  stray-file      no top-level files besides SKILL.md (and LOCAL.md in a project)
  local-md        LOCAL.md is required in a project and only belongs in a project (warn in the kit)
  file-map        every `references/...`, `scripts/...`, `templates/...`, `tests/...` path named in
                  SKILL.md exists
  harness-neutral SKILL.md names no specific harness or harness tool (Cursor, MiniMax, OpenBot,
                  Antigravity, "harness compatibility" sections, AskUserQuestion, TodoWrite,
                  ExitPlanMode, "Agent tool"); harness specifics live only in tools/skill_sync.py (warn)
  intake          generator skills (`*-gen`) describe an intake of exactly five questions

`--project` relaxes `outputs-clean` (projects keep real outputs) and requires a LOCAL.md in every
skill folder. Status: pass | warn | fail (fail on any error-level finding).

Usage: python tools/skill_lint.py [--skills-dir DIR] [--project] [--count 5] [--json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SUBDIRS = ("references", "scripts", "templates", "tests", "outputs")
COUNTED = ("references", "templates", "scripts", "tests")
ONE_EXT = ("references", "templates")
IGNORED = {".gitkeep", "__pycache__", ".pytest_cache"}
PATH_RX = re.compile(r"(?<![\w/.-])((?:references|scripts|templates|tests)/[\w./-]+\.\w+)")
INTAKE_RX = re.compile(r"intake", re.I)
QUESTION_RX = re.compile(r"^\s*(?:\d+[.)]\s|[-*]\s*\*\*Q?\d|\|\s*Q?\d+\s*\|)", re.M)
MARK_RX = re.compile(r"pytest\.mark\.(static|live)")
HARNESS_RX = re.compile(
    r"\b(Cursor|MiniMax|OpenBot|Antigravity|AskUserQuestion|TodoWrite|ExitPlanMode)\b"
    r"|\bAgent tool\b|harness[- ]compatib|^#+\s*harness", re.I | re.M)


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
    return [p for p in d.rglob("*") if p.is_file() and not (set(p.relative_to(d).parts) & IGNORED)]


def vendored_dirs(d: Path) -> list[Path]:
    return [p.parent for p in d.rglob(".vendored")] if d.is_dir() else []


def own_files(d: Path) -> list[Path]:
    """Files under d that are not inside a vendored subfolder."""
    vendored = vendored_dirs(d)
    return [p for p in files_in(d) if not any(v in p.parents for v in vendored)]


def count_items(d: Path) -> int:
    """Files under d; a subfolder holding a `.vendored` marker counts as a single item."""
    return len(vendored_dirs(d)) + len(own_files(d))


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


def harness_mentions(text: str) -> list[tuple[int, str]]:
    return [(n, m.group(0)) for n, line in enumerate(text.splitlines(), 1)
            for m in [HARNESS_RX.search(line)] if m]


def lint_skill(d: Path, count: int, project: bool) -> list[dict]:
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
    if (d / "state").exists():
        add("fail", "no-state", "state/ is retired; move runtime data into outputs/")
    for sub in COUNTED:
        if (d / sub).is_dir():
            n = count_items(d / sub)
            if n != count:
                add("fail", "count", f"{sub}/ has {n} item(s), exactly {count} required")
    for sub in ONE_EXT:
        exts = sorted({p.suffix.lower() or p.name for p in own_files(d / sub)})
        if len(exts) > 1:
            add("fail", "one-extension", f"{sub}/ mixes extensions {exts}")
        if sub == "references" and exts and exts != [".toon"]:
            add("warn", "references-toon", f"references/ uses {exts}; .toon expected")
    for p in own_files(d / "scripts"):
        if p.suffix != ".py":
            add("fail", "scripts-py", f"scripts/{p.relative_to(d / 'scripts').as_posix()} is not a .py file")
    stems = {p.stem for p in own_files(d / "scripts")} | {v.name for v in vendored_dirs(d / "scripts")}
    for p in files_in(d / "tests"):
        rel = p.relative_to(d / "tests").as_posix()
        if not re.fullmatch(r"test_[a-z0-9_]+\.py", rel):
            add("fail", "tests-name", f"tests/{rel} is not named test_<name>.py")
            continue
        if not MARK_RX.search(p.read_text(encoding="utf-8", errors="replace")):
            add("fail", "tests-name", f"tests/{rel} has no pytest.mark.static / live marker")
        if p.stem[5:] not in stems and "_" + p.stem[5:] not in stems:
            add("warn", "tests-name", f"tests/{rel} matches no scripts/{p.stem[5:]}.py")
    if not project:
        extra = files_in(d / "outputs")
        if extra:
            add("warn", "outputs-clean", f"outputs/ holds {len(extra)} local file(s)")
    allowed_top = {"SKILL.md", "LOCAL.md"} if project else {"SKILL.md"}
    for p in d.iterdir():
        if p.is_file() and p.name not in allowed_top and p.name not in IGNORED:
            add("warn", "local-md" if p.name == "LOCAL.md" else "stray-file",
                "LOCAL.md belongs only in a consumer repo" if p.name == "LOCAL.md" else p.name)
    if project and not (d / "LOCAL.md").is_file():
        add("fail", "local-md", "LOCAL.md missing")
    for rel in sorted(set(PATH_RX.findall(text))):
        if "<" in rel or "*" in rel:
            continue
        if not (d / rel).exists():
            add("warn", "file-map", f"SKILL.md names missing {rel}")
    for lineno, word in harness_mentions(text):
        add("warn", "harness-neutral", f"SKILL.md line {lineno} names {word!r}; keep harness specifics in skill_sync")
    if name.endswith("-gen"):
        n = intake_questions(text)
        if n != 5:
            add("fail", "intake", f"intake section lists {n} questions (need 5)")
    return out


def run(skills_dir: Path, count: int = 5, project: bool = False) -> dict:
    skills_dir = Path(skills_dir)
    if not skills_dir.is_dir():
        return {"status": "fail", "skills_dir": str(skills_dir), "skills": 0, "findings": [],
                "issues": [f"not a directory: {skills_dir}"]}
    findings: list[dict] = []
    dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith((".", "_")))
    for d in dirs:
        findings += lint_skill(d, count, project)
    fails = sum(f["level"] == "fail" for f in findings)
    warns = len(findings) - fails
    return {"status": "fail" if fails else "warn" if warns else "pass", "skills_dir": str(skills_dir),
            "skills": len(dirs), "findings": findings, "issues": []}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--skills-dir", type=Path, default=REPO / "skills", help="folder holding skill folders")
    ap.add_argument("--project", action="store_true", help="project mode: outputs allowed, LOCAL.md required")
    ap.add_argument("--count", "--max-files", dest="count", type=int, default=5,
                    help="exact item count for references/templates/scripts/tests")
    ap.add_argument("--json", action="store_true", help="print JSON")
    a = ap.parse_args(argv)
    res = run(a.skills_dir, a.count, a.project)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"{res['status']}: {res['skills']} skill(s), {len(res['findings'])} finding(s)")
        for f in res["findings"]:
            print(f"  {f['level']:4} {f['skill']}: {f['rule']}: {f['detail']}")
    return 1 if res["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
