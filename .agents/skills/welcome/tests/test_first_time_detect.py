import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "first_time_detect.py"


def run(*args):
    r = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
    return r.returncode, json.loads(r.stdout)


def test_selftest():
    code, res = run("--selftest", "--json")
    assert code == 0 and res["status"] == "ok"


def test_json_contract(tmp_path):
    code, res = run("--root", str(tmp_path), "--json")
    assert code == 0 and res["status"] == "ok" and res["mode"] == "first-time"


def test_legacy_state_cache_is_still_read(tmp_path):
    legacy = tmp_path / ".agents" / "skills" / "welcome" / "state"
    legacy.mkdir(parents=True)
    (legacy / "context.toon").write_text('HEAD: "abc1234"\n', encoding="utf-8")
    _, res = run("--root", str(tmp_path), "--json")
    assert res["mode"] == "returning" and res["cache_path"].endswith("state/context.toon")


def test_agents_without_cache_is_first_time(tmp_path):
    (tmp_path / ".agents").mkdir()
    _, res = run("--root", str(tmp_path), "--json")
    assert res["mode"] == "first-time" and res["has_agents"] is True
