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


def test_editorial_warnings_flag_drop_shadow_and_missing_viewbox(tmp_path):
    f = tmp_path / "shadow.html"
    f.write_text(
        '<!DOCTYPE html><html><head><title>t</title></head><body>'
        '<svg role="img" aria-labelledby="d-t d-d">'
        '<title id="d-t">Demo</title><desc id="d-d">Desc</desc>'
        '<defs><filter id="s"><feDropShadow dx="2" dy="2" stdDeviation="2"/></filter></defs>'
        '<rect width="100" height="50"/></svg></body></html>',
        encoding="utf-8",
    )
    rc, out, _ = run(SCRIPT, f, "--json")
    data = json.loads(out)
    assert rc == 0 and data["status"] == "ok"
    warns = data["files"][0]["warnings"]
    assert any("drop-shadow" in w for w in warns)
    assert any("viewBox" in w for w in warns)
