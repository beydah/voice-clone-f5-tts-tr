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
    code, res = run("todo_extract.py", "--selftest", "--json")
    assert code == 0 and res["status"] == "ok"


def test_clean_repo_is_ok(tmp_path):
    repo = make_repo(tmp_path / "r")
    _, res = run("todo_extract.py", "--repo", str(repo), "--json")
    assert res["status"] == "ok" and res["count"] == 0


def test_todo_is_found(tmp_path):
    repo = make_repo(tmp_path / "r")
    (repo / "b.py").write_text("x = 1  # TODO: fix rounding\n", encoding="utf-8")
    git(repo, "add", "b.py")
    _, res = run("todo_extract.py", "--repo", str(repo), "--json")
    assert res["status"] == "warn" and "rounding" in json.dumps(res["items"])


def test_limit_caps_results(tmp_path):
    repo = make_repo(tmp_path / "r")
    (repo / "c.py").write_text("".join(f"# TODO {i}\n" for i in range(10)), encoding="utf-8")
    git(repo, "add", "c.py")
    _, res = run("todo_extract.py", "--repo", str(repo), "--limit", "3", "--json")
    assert res["count"] <= 3
