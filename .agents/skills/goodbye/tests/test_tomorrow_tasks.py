"""Tests for scripts/tomorrow_tasks.py."""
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
    code, out = cli("tomorrow_tasks", "--selftest")
    assert code == 0 and json.loads(out)["status"] == "ok"


def test_json_status_on_empty_repo(tmp_path):
    git_repo(tmp_path)
    code, out = cli("tomorrow_tasks", "--root", str(tmp_path), "--json")
    assert code == 0 and json.loads(out)["status"] in ("ok", "warn")


def test_cache_written_to_welcome_outputs(tmp_path):
    git_repo(tmp_path)
    (tmp_path / "a.txt").write_text("x\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(tmp_path), "add", "a.txt"], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t.t",
                    "commit", "-q", "-m", "feat: x"], check=True)
    (tmp_path / ".agents" / "skills" / "welcome").mkdir(parents=True)
    _, out = cli("tomorrow_tasks", "--root", str(tmp_path), "--cache", "--json")
    assert json.loads(out)["cache"] == ".agents/skills/welcome/outputs/context.toon"
    data = load("_toon").loads((tmp_path / ".agents/skills/welcome/outputs/context.toon").read_text(encoding="utf-8"))
    assert data["Mode"] == "returning" and len(data["HEAD"]) == 40


def test_cache_skipped_without_welcome(tmp_path):
    git_repo(tmp_path)
    _, out = cli("tomorrow_tasks", "--root", str(tmp_path), "--cache", "--json")
    assert json.loads(out)["status"] == "warn"
