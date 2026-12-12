"""Read-only daily Git activity for the selected repository and independent products."""
from __future__ import annotations

import datetime as dt
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True

from _workspace_common import cli_parser, emit, git, invalid_root, repositories


def discover_repositories(root: Path) -> list[Path]:
    return repositories(Path(root).resolve())


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return git(repo, *args)


def collect_day(repo: Path, day: dt.date) -> dict:
    start = day.isoformat() + "T00:00:00+03:00"
    end = (day + dt.timedelta(days=1)).isoformat() + "T00:00:00+03:00"
    head = _git(repo, "rev-parse", "--verify", "HEAD")
    if head.returncode != 0:
        valid = _git(repo, "rev-parse", "--is-inside-work-tree")
        return {"date": day.isoformat(), "commits": [], "error": None if valid.returncode == 0 else valid.stderr.strip()}
    log = _git(repo, "log", f"--since={start}", f"--before={end}", "--pretty=format:%H%x1f%aI%x1f%s")
    commits = []
    if log.returncode == 0:
        for line in log.stdout.splitlines():
            parts = line.split("\x1f", 2)
            if len(parts) == 3:
                commits.append({"sha": parts[0], "authored_at": parts[1], "subject": parts[2]})
    return {"date": day.isoformat(), "commits": commits, "error": None if log.returncode == 0 else log.stderr.strip()}


def collect(root: Path, dates: list[dt.date]) -> dict:
    root = Path(root).resolve()
    error = invalid_root(root)
    issues = [error] if error else []
    projects = []
    for repo in discover_repositories(root) if not error else []:
        status = _git(repo, "status", "--porcelain")
        days = [collect_day(repo, day) for day in dates]
        if status.returncode or any(day["error"] for day in days):
            issues.append(f"Git metadata unavailable: {repo}")
        projects.append({"project": repo.name, "path": str(repo),
                         "dirty_entries": len(status.stdout.splitlines()) if status.returncode == 0 else None,
                         "status_error": None if status.returncode == 0 else status.stderr.strip(), "days": days})
    warnings = [] if projects or issues else ["No repositories found at selected root or direct product roots"]
    return {"status": "fail" if issues else "warn" if warnings else "pass", "root": str(root),
            "dates": [day.isoformat() for day in dates], "projects": projects, "issues": issues, "warnings": warnings}


def main() -> int:
    parser = cli_parser(__doc__)
    parser.add_argument("--date", action="append", help="ISO date; may be repeated (timezone +03:00)")
    args = parser.parse_args()
    try:
        dates = [dt.date.fromisoformat(day) for day in args.date] if args.date else [dt.date.today()]
    except ValueError:
        parser.error("--date must be a valid ISO date (YYYY-MM-DD)")
    return emit(collect(args.root, dates), args.json)


if __name__ == "__main__":
    raise SystemExit(main())
