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

TEMPLATE = SCRIPTS.parent / "templates" / "standup-tables.toon"


def test_selftest():
    code, res = run("standup_table.py", "--selftest", "--json")
    assert code == 0 and res["status"] == "ok"


def test_template_renders_five_rows_each():
    _, res = run("standup_table.py", "--input", str(TEMPLATE), "--json")
    assert res["status"] == "ok" and res["rows"] == {"yesterday": 5, "today": 5}
    assert "| When | What | Why | How | Net Value |" in res["markdown"]


def test_write_defaults_to_toon(tmp_path):
    out = tmp_path / "standup.toon"
    run("standup_table.py", "--input", str(TEMPLATE), "--write", str(out), "--json")
    assert out.read_text(encoding="utf-8").startswith("date:")


def test_missing_input_fails():
    code, res = run("standup_table.py", "--json")
    assert code == 1 and res["status"] == "fail"
