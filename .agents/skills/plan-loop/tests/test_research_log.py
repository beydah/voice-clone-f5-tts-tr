import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(name, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / name), *args], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout) if p.stdout.strip() else {}


def test_selftest_passes():
    code, res = run("research_log.py", "--selftest")
    assert code == 0 and res["status"] == "ok", res


def test_json_has_status():
    code, res = run("research_log.py", "--json", *ARGS_JSON)
    assert "status" in res and res["status"] in ("ok", "warn", "fail"), res
ARGS_JSON = ["--file", "missing-research.toon"]


def test_fills_template_rows(tmp_path):
    f = tmp_path / "r.toon"
    f.write_text((SCRIPTS.parent / "templates" / "research-notes.toon").read_text(encoding="utf-8"), encoding="utf-8")
    for i in range(5):
        _, res = run("research_log.py", "--json", "--file", str(f), "--add", "--query", f"q{i}", "--takeaway", "t", "--write")
        assert res["status"] == "ok", res
    _, res = run("research_log.py", "--json", "--file", str(f))
    assert res["status"] == "ok" and res["entries"] == 5, res


def test_add_without_query_fails(tmp_path):
    code, res = run("research_log.py", "--json", "--file", str(tmp_path / "r.toon"), "--add")
    assert code == 1 and res["status"] == "fail", res
