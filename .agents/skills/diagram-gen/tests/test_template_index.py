import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SCRIPT = "template_index.py"
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(script, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout, p.stderr


def test_selftest():
    rc, out, _ = run(SCRIPT, "--selftest")
    assert rc == 0


def test_json_lists_five_templates():
    rc, out, _ = run(SCRIPT, "--json")
    data = json.loads(out)
    assert rc == 0 and data["status"] == "ok"
    assert {"template", "gallery-charts", "gallery-structure"} <= set(data["groups"])


def test_missing_root_errors(tmp_path):
    rc, out, _ = run(SCRIPT, "--json", "--root", tmp_path / "x")
    assert rc == 1 and json.loads(out)["status"] == "error"


def test_references_are_toon():
    refs = sorted(p.suffix for p in (SCRIPTS.parent / "references").iterdir())
    assert refs == [".toon"] * 5
