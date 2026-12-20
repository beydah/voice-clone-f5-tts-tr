import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import _toon  # noqa: E402


def test_selftest_runs():
    r = subprocess.run([sys.executable, str(SCRIPTS / "_toon.py")], capture_output=True, text=True)
    assert r.returncode == 0


def test_roundtrip_table_and_text():
    doc = {"rows": [{"id": "a", "text": "x, y: z"}, {"id": "b", "text": "line1\nline2"}], "n": 3}
    assert _toon.loads(_toon.dumps(doc)) == doc


def test_every_reference_and_template_decodes():
    skill = SCRIPTS.parent
    files = list((skill / "references").glob("*.toon")) + list((skill / "templates").glob("*.toon"))
    assert len(files) == 10
    for f in files:
        assert isinstance(_toon.load(f), dict), f


def test_wrong_count_is_rejected():
    with pytest.raises(_toon.ToonError):
        _toon.loads("rows[2]{a}:\n  1\n")
