#!/usr/bin/env python3
"""Read-only daily Git activity report, the data source for a stand-up (`sup`) tour.

For each repository it reports, per requested day: commits (sha, time, author, subject, files
changed), plus the current branch, uncommitted entries, and commits not yet pushed.
Repositories: `--repo PATH` (repeatable), or every direct child of `--scan-dir` that is a Git
repository, or the current directory when neither is given. Days default to yesterday and
today; use `--date YYYY-MM-DD` (repeatable) or `--days N` (last N days including today).
Times are interpreted in the machine's local timezone.

Never writes to a repository. Status: pass | warn (nothing found) | fail (Git error).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

SEP = "\x1f"


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def is_repo(path: Path) -> bool:
    return path.is_dir() and git(path, "rev-parse", "--is-inside-work-tree").returncode == 0


def discover(repos: list[Path], scan_dir: Path | None) -> list[Path]:
    found = [Path(r).resolve() for r in repos]
    if scan_dir:
        found += [p.resolve() for p in sorted(Path(scan_dir).iterdir()) if is_repo(p) and (p / ".git").exists()]
    if not found:
        found = [Path.cwd()]
    seen, out = set(), []
    for p in found:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


def commits_for_day(repo: Path, day: dt.date) -> dict:
    start = f"{day.isoformat()} 00:00:00"
    end = f"{(day + dt.timedelta(days=1)).isoformat()} 00:00:00"
    if git(repo, "rev-parse", "--verify", "HEAD").returncode != 0:
        return {"date": day.isoformat(), "commits": [], "error": None}
    log = git(repo, "log", "--all", f"--since={start}", f"--until={end}", "--no-merges",
              f"--pretty=format:%H{SEP}%aI{SEP}%an{SEP}%s", "--shortstat")
    if log.returncode != 0:
        return {"date": day.isoformat(), "commits": [], "error": log.stderr.strip()}
    commits: list[dict] = []
    for line in log.stdout.splitlines():
        if SEP in line:
            sha, when, author, subject = (line.split(SEP, 3) + ["", "", "", ""])[:4]
            commits.append({"sha": sha[:10], "time": when, "author": author, "subject": subject, "summary": ""})
        elif line.strip() and commits:
            commits[-1]["summary"] = line.strip()
    return {"date": day.isoformat(), "commits": commits, "error": None}


def repo_report(repo: Path, days: list[dt.date]) -> dict:
    status = git(repo, "status", "--porcelain")
    branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    ahead = git(repo, "rev-list", "--count", "@{u}..HEAD")
    day_reports = [commits_for_day(repo, d) for d in days]
    errors = [d["error"] for d in day_reports if d["error"]]
    if status.returncode:
        errors.append(status.stderr.strip())
    return {"project": repo.name, "path": str(repo),
            "branch": branch.stdout.strip() if branch.returncode == 0 else None,
            "dirty_entries": len(status.stdout.splitlines()) if status.returncode == 0 else None,
            "uncommitted": status.stdout.splitlines()[:50] if status.returncode == 0 else [],
            "unpushed": int(ahead.stdout.strip()) if ahead.returncode == 0 and ahead.stdout.strip().isdigit() else None,
            "commit_count": sum(len(d["commits"]) for d in day_reports),
            "days": day_reports, "errors": errors}


def collect(repos: list[Path], dates: list[dt.date]) -> dict:
    projects, issues = [], []
    for repo in repos:
        if not is_repo(repo):
            issues.append(f"not a Git repository: {repo}")
            continue
        rep = repo_report(repo, dates)
        issues += [f"{repo.name}: {e}" for e in rep["errors"]]
        projects.append(rep)
    warnings = [] if projects or issues else ["no repositories found"]
    return {"status": "fail" if issues else "warn" if warnings else "pass",
            "dates": [d.isoformat() for d in dates], "projects": projects,
            "total_commits": sum(p["commit_count"] for p in projects), "issues": issues, "warnings": warnings}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", action="append", type=Path, default=[], help="repository path (repeatable)")
    ap.add_argument("--scan-dir", type=Path, help="include every direct child Git repository")
    ap.add_argument("--date", action="append", help="ISO date (repeatable)")
    ap.add_argument("--days", type=int, help="last N days including today")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    today = dt.date.today()
    try:
        if a.date:
            dates = sorted({dt.date.fromisoformat(d) for d in a.date})
        else:
            n = a.days if a.days and a.days > 0 else 2
            dates = [today - dt.timedelta(days=i) for i in range(n - 1, -1, -1)]
    except ValueError:
        ap.error("--date must be YYYY-MM-DD")
    res = collect(discover(a.repo, a.scan_dir), dates)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"status: {res['status']}, commits: {res['total_commits']}")
        for p in res["projects"]:
            print(f"  {p['project']} [{p['branch']}] dirty={p['dirty_entries']} unpushed={p['unpushed']}")
            for d in p["days"]:
                for c in d["commits"]:
                    print(f"    {d['date']} {c['sha']} {c['subject']}")
    return 1 if res["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
