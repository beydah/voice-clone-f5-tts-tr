import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(script, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / script), *args, "--json"],
                       capture_output=True, text=True, encoding="utf-8")
    return p.returncode, json.loads(p.stdout)


def test_selftest():
    code, out = run("html_size_budget.py", "--selftest")
    assert code == 0 and out["status"] == "ok"


def test_small_page_ok(tmp_path):
    f = tmp_path / "p.html"
    f.write_text("<html><body><h1>ok</h1></body></html>", encoding="utf-8")
    code, out = run("html_size_budget.py", "--file", str(f))
    assert out["status"] == "ok" and out["bytes"] > 0


def test_external_script_fails(tmp_path):
    f = tmp_path / "p.html"
    f.write_text('<html><head><script src="https://cdn.example.com/x.js"></script></head></html>', encoding="utf-8")
    code, out = run("html_size_budget.py", "--file", str(f))
    assert code == 1 and out["status"] == "fail" and "external_requests" in out["flags"]


def test_over_budget_fails(tmp_path):
    f = tmp_path / "p.html"
    f.write_text("<p>" + "x" * 2000 + "</p>", encoding="utf-8")
    code, out = run("html_size_budget.py", "--file", str(f), "--max-bytes", "100")
    assert out["status"] == "fail" and "over_budget" in out["flags"]
