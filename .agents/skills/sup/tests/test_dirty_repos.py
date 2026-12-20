import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(name, *args, cwd=None):
    r = subprocess.run([sys.executable, str(SCRIPTS / name), *args], capture_output=True, text=True, cwd=cwd)
    return r.returncode, json.loads(r.stdout)


def git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True,
                   env={**__import__("os").environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})


def make_repo(path):
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q")
    (path / "a.txt").write_text("one\n", encoding="utf-8")
    git(path, "add", "a.txt")
    git(path, "commit", "-q", "-m", "feat: first")
    return path



def test_selftest():
    code, res = run("dirty_repos.py", "--selftest", "--json")
    assert code == 0 and res["status"] == "ok"


def test_clean_repo_is_ok(tmp_path):
    make_repo(tmp_path / "r")
    _, res = run("dirty_repos.py", "--root", str(tmp_path), "--json")
    assert res["status"] == "ok" and res["repos"] == 1


def test_dirty_repo_is_listed(tmp_path):
    repo = make_repo(tmp_path / "r")
    (repo / "a.txt").write_text("changed\n", encoding="utf-8")
    _, res = run("dirty_repos.py", "--root", str(tmp_path), "--json")
    assert res["status"] == "warn" and len(res["dirty"]) == 1


def test_no_repos_found(tmp_path):
    _, res = run("dirty_repos.py", "--root", str(tmp_path), "--json")
    assert res["repos"] == 0 and res["dirty"] == []
