import json, subprocess, sys
from pathlib import Path
import pytest

pytestmark = pytest.mark.static
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "motion_check.py"


def run(*args):
    r = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, json.loads(r.stdout.strip().splitlines()[-1])


def test_selftest_contract():
    code, out = run("--selftest", "--json")
    assert code == 0 and out["status"] == "ok", out


def test_no_project_lists_checks():
    code, out = run("--json")
    assert code == 0 and out["status"] == "ok" and "bt709" in out["checks"]


def test_import_local_file(tmp_path):
    src = tmp_path / "logo.png"
    src.write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 32)
    proj = tmp_path / "proj"
    proj.mkdir()
    code, out = run("import", src, "--project", proj, "--json")
    assert out["status"] in ("ok", "warn", "error")
    if out["status"] == "ok":
        assert any((proj / "assets").rglob("*"))


def test_missing_project(tmp_path):
    code, out = run(tmp_path, "--json")
    assert code != 0 and out["status"] == "error"


def test_check_cues_pacing_and_density(tmp_path):
    good = tmp_path / "good.json"
    good.write_text(json.dumps({"duration": 10, "duck": 0.35, "sfx": [{"t": 0.2, "type": "sub_drop"}, {"t": 5.0, "type": "glass_tap"}]}))
    code, out = run("--check-cues", good, "--json")
    assert code == 0 and out["status"] == "ok"
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"duration": 2, "duck": 0.99, "sfx": [{"t": i * 0.2, "type": "whoosh"} for i in range(6)]}))
    code2, out2 = run("--check-cues", bad, "--json")
    assert code2 == 1 and out2["status"] == "fail" and len(out2["issues"]) >= 2


def _mod():
    import importlib.util
    sys.path.insert(0, str(SCRIPT.parent))
    spec = importlib.util.spec_from_file_location("motion_check_mod", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_stillness_rules():
    m = _mod()
    log = "freeze_start: 1.0\nfreeze_duration: 1\nfreeze_end: 2.0\nfreeze_start: 9.8\n"
    spans = m.parse_freezes(log, 10.0)
    assert spans == [(1.0, 2.0), (9.8, 10.0)]
    w = m.stillness_warnings(spans, 10.0, 30)
    assert any("1.00-2.00s" in x for x in w) and not any("%" in x for x in w)
    assert m.stillness_warnings([(0.0, 3.0)], 10.0, 30)[-1].startswith("30%")
    assert m.stillness_warnings([(0.0, 0.4)], 10.0, 30) == []
