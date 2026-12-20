import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(script, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / script), *args], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout)


def test_selftest():
    code, out = run("asset_budget.py", "--selftest")
    assert code == 0 and out["status"] == "ok"


def test_lists_over_budget(tmp_path):
    f = tmp_path / "in.json"
    f.write_text('{"limit":100,"bytes":{"a":50,"b":150,"c":200}}', encoding="utf-8")
    code, out = run("asset_budget.py", "--input", str(f), "--json")
    assert code == 0 and out["status"] == "ok" and sorted(out["result"]) == ["b", "c"]


def test_missing_file_fails(tmp_path):
    code, out = run("asset_budget.py", "--input", str(tmp_path / "none.json"), "--json")
    assert code == 1 and out["status"] == "fail"
