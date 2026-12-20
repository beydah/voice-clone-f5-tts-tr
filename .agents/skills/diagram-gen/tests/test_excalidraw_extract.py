import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SCRIPT = "excalidraw_extract.py"
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(script, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout, p.stderr


def test_selftest():
    rc, out, _ = run(SCRIPT, "--selftest")
    assert rc == 0


def test_json_status_and_behavior(tmp_path):
    f = tmp_path / "a.excalidraw"
    els = [{"id": "a", "type": "rectangle", "x": 0, "y": 0, "width": 10, "height": 10}]
    f.write_text(json.dumps({"type": "excalidraw", "elements": els}), encoding="utf-8")
    rc, out, _ = run(SCRIPT, f, "--json")
    data = json.loads(out)
    assert rc == 0 and data["status"] == "ok"
    assert data["scene"]["analysis"]["nodes_total"] == 1


def test_invalid_json_fails(tmp_path):
    f = tmp_path / "bad.excalidraw"
    f.write_text("{not json", encoding="utf-8")
    rc, _, _ = run(SCRIPT, f, "--json")
    assert rc != 0
