import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "ai_config_audit.py"


def run(*args):
    r = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
    return r.returncode, json.loads(r.stdout)


def test_selftest():
    code, res = run("--selftest", "--json")
    assert code == 0 and res["status"] == "ok"


def test_json_contract(tmp_path):
    _, res = run("--root", str(tmp_path), "--json")
    assert res["status"] in ("ok", "warn", "fail")


def test_present_agents_md_is_found(tmp_path):
    (tmp_path / "AGENTS.md").write_text("# Agents\n", encoding="utf-8")
    _, res = run("--root", str(tmp_path), "--json")
    assert "AGENTS.md" in json.dumps(res)


def test_secret_value_is_never_printed(tmp_path):
    (tmp_path / "CLAUDE.md").write_text("api_key = " + "sk-" + "THISISSECRET" + "123456789" + "\n", encoding="utf-8")
    _, res = run("--root", str(tmp_path), "--json")
    assert "THISISSECRET" not in json.dumps(res)
