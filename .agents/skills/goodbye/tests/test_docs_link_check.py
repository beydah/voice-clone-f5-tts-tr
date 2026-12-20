"""Tests for scripts/docs_link_check.py."""
import importlib.util
import json
import os
import subprocess
import sys

import pytest

pytestmark = pytest.mark.static
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def cli(name, *args, cwd=None):
    out = subprocess.run([sys.executable, os.path.join(SCRIPTS, name + ".py"), *args],
                         capture_output=True, text=True, cwd=cwd)
    return out.returncode, out.stdout


def git_repo(path):
    subprocess.run(["git", "init", "-q", str(path)], check=True)


def test_selftest():
    code, out = cli("docs_link_check", "--selftest")
    assert code == 0 and json.loads(out)["status"] == "ok"


def test_json_status_clean(tmp_path):
    (tmp_path / "a.md").write_text("[ok](b.md)\n", encoding="utf-8")
    (tmp_path / "b.md").write_text("x\n", encoding="utf-8")
    code, out = cli("docs_link_check", "--root", str(tmp_path), "--json")
    assert code == 0 and json.loads(out)["status"] == "ok"


def test_finds_broken_link(tmp_path):
    (tmp_path / "a.md").write_text("[gone](missing.md) [web](https://x.y)\n", encoding="utf-8")
    _, out = cli("docs_link_check", "--root", str(tmp_path), "--json")
    res = json.loads(out)
    assert res["status"] != "ok" and "missing.md" in out


def test_ignores_outputs_folder(tmp_path):
    (tmp_path / "outputs").mkdir()
    (tmp_path / "outputs" / "a.md").write_text("[gone](missing.md)\n", encoding="utf-8")
    _, out = cli("docs_link_check", "--root", str(tmp_path), "--json")
    assert json.loads(out)["status"] == "ok"
