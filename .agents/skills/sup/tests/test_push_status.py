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
    code, res = run("push_status.py", "--selftest", "--json")
    assert code == 0 and res["status"] == "ok"


def test_json_contract(tmp_path):
    repo = make_repo(tmp_path / "r")
    _, res = run("push_status.py", "--repo", str(repo), "--json")
    assert res["status"] in ("ok", "warn") and len(res["repos"]) == 1


def test_repo_without_remote_is_reported(tmp_path):
    repo = make_repo(tmp_path / "r")
    _, res = run("push_status.py", "--repo", str(repo), "--json")
    assert "remote" in json.dumps(res["repos"][0]).lower()


def test_not_a_repo_fails(tmp_path):
    code, res = run("push_status.py", "--repo", str(tmp_path), "--json")
    assert code == 1 and res["status"] == "fail"
