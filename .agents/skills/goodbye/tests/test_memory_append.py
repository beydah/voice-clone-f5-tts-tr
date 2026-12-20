"""Tests for scripts/memory_append.py."""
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
    code, out = cli("memory_append", "--selftest")
    assert code == 0 and json.loads(out)["status"] == "ok"


def test_json_status_on_missing_file(tmp_path):
    code, out = cli("memory_append", "--file", str(tmp_path / "MEMORY.toon"), "--json")
    assert code == 0 and json.loads(out)["status"] in ("ok", "warn")


def test_append_keeps_old_rows(tmp_path):
    f = tmp_path / "MEMORY.toon"
    for d, e in (("2026-01-01", "first fact"), ("2026-01-02", "second fact")):
        code, _ = cli("memory_append", "--file", str(f), "--entry", e, "--date", d, "--write", "--json")
        assert code == 0
    T = load("_toon")
    rows = T.loads(f.read_text(encoding="utf-8"))["entries"]
    assert [r["fact"] for r in rows] == ["first fact", "second fact"]


def test_refuses_secret(tmp_path):
    code, out = cli("memory_append", "--file", str(tmp_path / "M.toon"), "--entry",
                    "api_key=abcdefghijklmnop", "--json")
    assert code == 1 and json.loads(out)["status"] == "fail"
