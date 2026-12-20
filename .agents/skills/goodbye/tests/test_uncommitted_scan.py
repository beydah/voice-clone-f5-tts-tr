"""Tests for scripts/uncommitted_scan.py."""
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
    code, out = cli("uncommitted_scan", "--selftest")
    assert code == 0 and json.loads(out)["status"] == "ok"


def test_json_status_clean_repo(tmp_path):
    git_repo(tmp_path)
    code, out = cli("uncommitted_scan", "--repo", str(tmp_path), "--json")
    assert code == 0 and "status" in json.loads(out)


def test_flags_env_file(tmp_path):
    git_repo(tmp_path)
    (tmp_path / ".env").write_text("A=1\n", encoding="utf-8")
    (tmp_path / "ok.txt").write_text("x\n", encoding="utf-8")
    _, out = cli("uncommitted_scan", "--repo", str(tmp_path), "--json")
    assert ".env" in out and "ok.txt" in out


def test_not_a_repo(tmp_path):
    _, out = cli("uncommitted_scan", "--repo", str(tmp_path / "nope"), "--json")
    assert "error" in out
