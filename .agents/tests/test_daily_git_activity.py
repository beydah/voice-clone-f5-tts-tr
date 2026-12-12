import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
TOOL = Path(__file__).resolve().parents[1] / "tools" / "daily_git_activity.py"


def load():
    spec = importlib.util.spec_from_file_location("daily_git_activity", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def cli(*args):
    r = subprocess.run([sys.executable, str(TOOL), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout
import datetime as dt
import shutil

needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")


def git(repo, *args, env=None):
    import os
    e = {**os.environ, **(env or {})}
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=T", "-c", "user.email=t@example.com", *args],
                   check=True, capture_output=True, env=e)


def make_repo(path, when=None, subject="first commit"):
    path.mkdir(parents=True)
    git(path, "init", "-q")
    (path / "a.txt").write_text("a", encoding="utf-8")
    git(path, "add", "a.txt")
    stamp = (when or dt.datetime.now()).strftime("%Y-%m-%dT%H:%M:%S")
    git(path, "commit", "-q", "-m", subject, env={"GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp})
    return path


@needs_git
def test_reports_todays_commit_and_dirty_entries(tmp_path):
    mod = load()
    repo = make_repo(tmp_path / "proj")
    (repo / "new.txt").write_text("x", encoding="utf-8")
    res = mod.collect([repo], [dt.date.today()])
    proj = res["projects"][0]
    assert res["status"] == "pass" and res["total_commits"] == 1
    assert proj["days"][0]["commits"][0]["subject"] == "first commit"
    assert proj["dirty_entries"] == 1 and proj["unpushed"] is None


@needs_git
def test_other_day_has_no_commits(tmp_path):
    mod = load()
    repo = make_repo(tmp_path / "proj", when=dt.datetime.now() - dt.timedelta(days=3))
    res = mod.collect([repo], [dt.date.today()])
    assert res["total_commits"] == 0
    assert mod.collect([repo], [dt.date.today() - dt.timedelta(days=3)])["total_commits"] == 1


@needs_git
def test_scan_dir_discovers_child_repos_only(tmp_path):
    mod = load()
    make_repo(tmp_path / "a")
    make_repo(tmp_path / "b")
    (tmp_path / "plain").mkdir()
    found = mod.discover([], tmp_path)
    assert sorted(p.name for p in found) == ["a", "b"]


def test_non_repo_is_reported_as_issue(tmp_path):
    mod = load()
    (tmp_path / "x").mkdir()
    res = mod.collect([tmp_path / "x"], [dt.date.today()])
    assert res["status"] == "fail" and "not a Git repository" in res["issues"][0]


@needs_git
def test_cli_json_with_explicit_date(tmp_path):
    make_repo(tmp_path / "p")
    code, out = cli("--repo", tmp_path / "p", "--date", dt.date.today().isoformat(), "--json")
    data = json.loads(out)
    assert code == 0 and data["status"] == "pass" and data["dates"] == [dt.date.today().isoformat()]
