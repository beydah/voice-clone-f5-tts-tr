import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SCRIPT = "mermaid_extract.py"
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(script, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout, p.stderr


def test_selftest():
    rc, out, _ = run(SCRIPT, "--selftest")
    assert rc == 0


def test_json_status_and_behavior(tmp_path):
    f = tmp_path / "a.mmd"
    f.write_text("flowchart LR\n  A[Start] --> B[End]\n", encoding="utf-8")
    rc, out, _ = run(SCRIPT, f, "--json")
    data = json.loads(out)
    assert rc == 0 and data["status"] == "ok"
    assert data["diagrams"][0]["analysis"]["nodes_total"] == 2
    assert data["diagrams"][0]["analysis"]["edges_total"] == 1


def test_missing_file_fails(tmp_path):
    rc, _, err = run(SCRIPT, tmp_path / "nope.mmd", "--json")
    assert rc == 2 and "no such file" in err
