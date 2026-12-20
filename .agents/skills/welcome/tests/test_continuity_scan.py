import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "continuity_scan.py"


def run(*args):
    r = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
    return r.returncode, json.loads(r.stdout)


def test_selftest():
    code, res = run("--selftest", "--json")
    assert code == 0 and res["status"] == "ok"


def test_empty_root_is_ok(tmp_path):
    _, res = run("--root", str(tmp_path), "--json")
    assert res["status"] == "ok" and res["open_tasks"] == []


def test_open_task_is_reported(tmp_path):
    role = tmp_path / ".agents" / "roles" / "01_dev"
    role.mkdir(parents=True)
    (role / "TASKS.toon").write_text('tasks[1]{id,status,title,done_at}:\n  T01,open,ship it,""\n', encoding="utf-8")
    _, res = run("--root", str(tmp_path), "--json")
    assert res["status"] == "warn" and res["open_tasks"][0]["task"] == "ship it"


def test_broken_tasks_file_does_not_crash(tmp_path):
    role = tmp_path / ".agents" / "roles" / "01_dev"
    role.mkdir(parents=True)
    (role / "TASKS.toon").write_text("tasks[3]{id}:\n  T01\n", encoding="utf-8")
    code, res = run("--root", str(tmp_path), "--json")
    assert "status" in res and res["open_tasks"] == []
