#!/usr/bin/env python3
"""Distribute canonical skills to the global skill directories of every supported harness.

Source of truth: `<repo>/skills/<name>/` - SKILL.md plus references/, scripts/, templates/ and tests/.
This file is the one place that knows about individual harnesses; SKILL.md files stay harness-neutral.
Targets (global, per user):
  ~/.claude/skills            Claude Code
  ~/.codex/skills             Codex
  ~/.agents/skills            generic agents folder
  ~/.gemini/skills            Gemini CLI  (only when ~/.gemini exists, or --all-harnesses)
  ~/.gemini/antigravity/skills  Antigravity (same condition)
Cursor and MiniMax Code read ~/.claude, ~/.codex and ~/.agents skills, so they need no target of their own.
OpenBot imports zipped skills: `--openbot-dist dist/openbot` writes one zip per skill to import in its UI.
Optional project targets: `--project DIR` adds `DIR/.agents/skills` when that folder exists.

Rules:
  * Default is a dry run. `--apply` or `--install-global` writes.
  * Nothing is deleted unless `--prune` is given: then files inside a synced skill folder that no
    longer exist in the source are removed (never `LOCAL.md` or `outputs/`). Only the skills being
    synced are touched; other skills in a target folder are left alone.
  * `state/` is retired (runtime data now lives in outputs/). With `--prune`, a target's leftover
    `state/` folder is removed only when it is empty or holds just `.gitkeep`; a `state/` with real
    data is never touched and is listed under `state_kept` so it can be moved into outputs/ by hand.
  * `LOCAL.md` inside a skill folder is a project/user override: it is never copied and never
    overwritten, so local differences survive every sync.
  * `outputs/` and caches are never copied; `tests/` is copied like any other skill folder.

Usage: python tools/skill_sync.py [--skills welcome,sup] [--install-global] [--json]
Output: JSON with a mandatory `status` (pass = already in sync, changes = pending dry run,
applied = files written, fail = error) plus the list of changed files.
"""
from __future__ import annotations

import argparse
import filecmp
import json
import re
import shutil
import sys
from pathlib import Path

CANONICAL_SKILLS = ("plan-loop", "welcome", "goodbye", "sup", "content-loop", "search-audit",
                    "site-check-up", "ui-optimization", "artifact-gen", "diagram-gen", "image-gen",
                    "video-gen", "audio-gen", "ops-triage", "wp-live-change")
SKIP_PARTS = {"outputs", "__pycache__", ".pytest_cache", "node_modules"}
RETIRED = "state"  # legacy runtime-data folder; never copied, pruned only when empty
REPO = Path(__file__).resolve().parents[1]


def global_roots(home: Path, all_harnesses: bool = False) -> list[Path]:
    roots = [home / ".claude" / "skills", home / ".codex" / "skills", home / ".agents" / "skills"]
    if all_harnesses or (home / ".gemini").is_dir():
        roots += [home / ".gemini" / "skills", home / ".gemini" / "antigravity" / "skills"]
    return roots


def skill_files(src: Path) -> list[Path]:
    """Relative file paths of one skill that may be copied."""
    out = []
    for p in sorted(src.rglob("*")):
        rel = p.relative_to(src)
        if not p.is_file() or rel.name == "LOCAL.md" or p.suffix == ".pyc":
            continue
        if set(rel.parts[:-1]) & SKIP_PARTS or rel.parts[0] == RETIRED:
            continue
        out.append(rel)
    return out


def plan(source: Path, skills: list[str], targets: list[Path]) -> tuple[list[dict], list[str]]:
    changes: list[dict] = []
    errors: list[str] = []
    for skill in skills:
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", skill):
            errors.append(f"invalid skill name: {skill!r}")
            continue
        src = source / skill
        if src.is_symlink():
            errors.append(f"{skill}: symlinked source directory is not supported")
            continue
        if not (src / "SKILL.md").is_file():
            errors.append(f"{skill}: SKILL.md not found in {source}")
            continue
        entries = skill_files(src)
        if any((src / rel).is_symlink() or any(parent.is_symlink() for parent in (src / rel).parents if parent != src and src in parent.parents) for rel in entries):
            errors.append(f"{skill}: symlinked source files are not supported")
            continue
        for root in targets:
            try:
                if root.resolve() == source.resolve():
                    continue  # the source itself, e.g. repo cloned to ~/.agents
            except OSError:
                pass
            for rel in entries:
                dst = root / skill / rel
                if dst.is_symlink() or any(parent.is_symlink() for parent in dst.parents):
                    errors.append(f"{skill}: refusing symlinked destination: {dst}")
                    continue
                if dst.exists() and not dst.is_file():
                    errors.append(f"{skill}: destination is not a regular file: {dst}")
                    continue
                if not dst.is_file() or not filecmp.cmp(src / rel, dst, shallow=False):
                    changes.append({"skill": skill, "src": str(src / rel), "dst": str(dst), "new": not dst.is_file()})
    return changes, errors


def stale(source: Path, skills: list[str], targets: list[Path]) -> list[dict]:
    """Files in target skill folders that the source no longer has (prune candidates)."""
    out: list[dict] = []
    for skill in skills:
        src = source / skill
        if not (src / "SKILL.md").is_file():
            continue
        keep = {rel.as_posix() for rel in skill_files(src)}
        for root in targets:
            dst_dir = root / skill
            try:
                if root.resolve() == source.resolve() or not dst_dir.is_dir() or dst_dir.is_symlink():
                    continue
            except OSError:
                continue
            for p in sorted(dst_dir.rglob("*")):
                rel = p.relative_to(dst_dir)
                if not p.is_file() or p.is_symlink() or rel.name == "LOCAL.md":
                    continue
                if set(rel.parts[:-1]) & SKIP_PARTS or rel.parts[0] == RETIRED:
                    continue
                if rel.as_posix() not in keep:
                    out.append({"skill": skill, "dst": str(p)})
    return out


def retired_state(skills: list[str], targets: list[Path], source: Path) -> tuple[list[str], list[str]]:
    """Leftover `state/` folders in targets: (removable = empty or only .gitkeep, kept = real data)."""
    removable, kept = [], []
    for skill in skills:
        for root in targets:
            d = root / skill / RETIRED
            try:
                if root.resolve() == source.resolve() or not d.is_dir() or d.is_symlink():
                    continue
            except OSError:
                continue
            files = [p for p in d.rglob("*") if p.is_file()]
            (removable if all(p.name == ".gitkeep" for p in files) else kept).append(str(d))
    return removable, kept


def remove_dirs(dirs: list[str]) -> None:
    for d in dirs:
        shutil.rmtree(d)


def remove(stale_files: list[dict]) -> None:
    for c in stale_files:
        p = Path(c["dst"])
        p.unlink()
        parent = p.parent
        while parent.name not in {"skills", ""} and parent.is_dir() and not any(parent.iterdir()):
            parent.rmdir()
            parent = parent.parent


def apply(changes: list[dict]) -> None:
    for c in changes:
        dst = Path(c["dst"])
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(c["src"], dst)


def run(source: Path, home: Path, skills: list[str] | None = None, project: Path | None = None,
        write: bool = False, global_only: bool = False, all_harnesses: bool = False,
        prune: bool = False) -> dict:
    source = Path(source)
    if skills is None:
        skills = [s for s in CANONICAL_SKILLS if (source / s).is_dir()] or sorted(
            p.name for p in source.iterdir() if (p / "SKILL.md").is_file()) if source.is_dir() else []
    targets = global_roots(Path(home), all_harnesses)
    if project is not None and not global_only:
        proj = Path(project) / ".agents" / "skills"
        if proj.is_dir():
            targets.append(proj)
    if not source.is_dir():
        return {"status": "fail", "source": str(source), "applied": False, "count": 0, "changes": [],
                "pruned": [], "pruned_state": [], "state_kept": [],
                "errors": [f"source directory missing: {source}"]}
    changes, errors, pruned, state_dirs, state_kept = [], [], [], [], []
    try:
        changes, errors = plan(source, skills, targets)
        if prune:
            pruned = stale(source, skills, targets)
            state_dirs, state_kept = retired_state(skills, targets, source)
        if write and not errors:
            apply(changes)
            remove(pruned)
            remove_dirs(state_dirs)
    except OSError as exc:
        errors.append(f"sync failed: {exc}")
    pending = changes or pruned or state_dirs
    status = "fail" if errors else ("applied" if write and pending else "pass" if not pending else "changes")
    return {"status": status, "source": str(source), "skills": skills, "targets": [str(t) for t in targets],
            "applied": bool(write and not errors), "count": len(changes), "changes": changes,
            "pruned": pruned, "pruned_state": state_dirs, "state_kept": state_kept, "errors": errors}


def openbot_dist(source: Path, skills: list[str], out: Path) -> list[str]:
    """Write one importable zip per skill for OpenBot (it stores imported skills as app-managed zips)."""
    import zipfile
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for name in skills:
        src = source / name
        if not (src / "SKILL.md").is_file():
            continue
        dest = out / f"{name}.zip"
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
            for f in skill_files(src):
                z.write(src / f, (Path(name) / f).as_posix())
        written.append(str(dest))
    return written


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", type=Path, default=REPO / "skills", help="canonical skills directory")
    ap.add_argument("--skills", help="comma separated skill names (default: the canonical skills)")
    ap.add_argument("--home", type=Path, default=Path.home(), help="home directory holding the harness folders")
    ap.add_argument("--project", type=Path, help="also sync into DIR/.agents/skills if it exists")
    ap.add_argument("--apply", action="store_true", help="write changes (default is a dry run)")
    ap.add_argument("--install-global", action="store_true", help="write only the global harness directories")
    ap.add_argument("--all-harnesses", action="store_true", help="include Gemini CLI and Antigravity even if ~/.gemini is absent")
    ap.add_argument("--prune", action="store_true", help="also remove files the source no longer has (synced skills only)")
    ap.add_argument("--openbot-dist", type=Path, metavar="DIR", help="write <skill>.zip files for OpenBot import into DIR and exit")
    ap.add_argument("--json", action="store_true", help="print JSON")
    a = ap.parse_args(argv)
    skills = [s.strip() for s in a.skills.split(",") if s.strip()] if a.skills else None
    if a.openbot_dist:
        names = skills or sorted(p.name for p in a.source.iterdir() if (p / "SKILL.md").is_file())
        files = openbot_dist(a.source, names, a.openbot_dist)
        res = {"status": "pass" if files else "fail", "openbot_zips": files}
        print(json.dumps(res, ensure_ascii=False, indent=2) if a.json else f"{res['status']}: {len(files)} zip(s) in {a.openbot_dist}")
        return 0 if files else 1
    res = run(a.source, a.home, skills, a.project, write=a.apply or a.install_global,
              global_only=a.install_global, all_harnesses=a.all_harnesses, prune=a.prune)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"{res['status']}: {res['count']} file(s) to copy, {len(res['pruned'])} to prune, "
              f"{len(res['pruned_state'])} empty state/ to remove")
        for d in res["state_kept"]:
            print(f"  state/ with data left in place (move it into outputs/): {d}")
        for e in res["errors"]:
            print(f"  error: {e}")
    return 1 if res["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
