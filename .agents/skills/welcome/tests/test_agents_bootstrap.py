import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "agents_bootstrap.py"


def run(*args):
    r = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
    return r.returncode, json.loads(r.stdout)


def test_selftest():
    code, res = run("--selftest", "--json")
    assert code == 0 and res["status"] == "ok"


def test_dry_run_reports_missing_without_writing(tmp_path):
    _, res = run("--root", str(tmp_path), "--json")
    assert "status" in res
    assert not (tmp_path / ".agents").exists()


def test_write_creates_role_files(tmp_path):
    run("--root", str(tmp_path), "--role", "01_dev", "--write", "--json")
    role = tmp_path / ".agents" / "roles" / "01_dev"
    names = sorted(p.name for p in role.iterdir())
    assert names == ["AGENT.md", "KNOWLEDGE.toon", "MEMORY.toon", "RULES.toon", "TASKS.toon"]


def test_bad_role_name_is_rejected(tmp_path):
    _, res = run("--root", str(tmp_path), "--role", "Bad Name", "--write", "--json")
    assert "fail" in json.dumps(res)
    assert not (tmp_path / ".agents" / "roles" / "Bad Name").exists()
