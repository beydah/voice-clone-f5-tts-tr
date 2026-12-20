import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SCRIPT = "self_check.py"
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(script, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout, p.stderr


def test_selftest():
    rc, out, _ = run(SCRIPT, "--selftest")
    assert rc == 0


def test_template_passes():
    rc, out, _ = run(SCRIPT, SCRIPTS.parent / "templates" / "template.html", "--json")
    data = json.loads(out)
    assert data["status"] == "ok" and data["files"][0]["ok"] is True


def test_plain_text_fails(tmp_path):
    f = tmp_path / "x.html"
    f.write_text("<p>no svg</p>", encoding="utf-8")
    rc, out, _ = run(SCRIPT, f, "--json")
    data = json.loads(out)
    assert data["status"] == "fail" and data["files"][0]["errors"]
