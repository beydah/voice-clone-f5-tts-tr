import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SCRIPT = "drawio_extract.py"
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(script, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout, p.stderr


def test_selftest():
    rc, out, _ = run(SCRIPT, "--selftest")
    assert rc == 0


def test_json_status_and_behavior(tmp_path):
    f = tmp_path / "a.drawio"
    f.write_text('<mxfile><diagram name="p"><mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
                 '<mxCell id="2" value="Box" vertex="1" parent="1"><mxGeometry x="0" y="0" width="80" height="40" as="geometry"/></mxCell>'
                 '</root></mxGraphModel></diagram></mxfile>', encoding="utf-8")
    rc, out, _ = run(SCRIPT, f, "--json")
    data = json.loads(out)
    assert rc == 0 and data["status"] == "ok"
    assert data["pages_total"] == 1 and data["pages"][0]["name"] == "p"


def test_not_xml_fails(tmp_path):
    f = tmp_path / "bad.drawio"
    f.write_text("hello", encoding="utf-8")
    rc, _, _ = run(SCRIPT, f, "--json")
    assert rc != 0
