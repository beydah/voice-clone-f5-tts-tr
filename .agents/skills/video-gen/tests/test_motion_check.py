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


def _clip(path, frames, fps=30, size=64):
    np = pytest.importorskip("numpy")
    m = _mod()
    p = subprocess.Popen([m.ffmpeg_exe(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{size}x{size}", "-r", str(fps), "-i", "-",
                          "-c:v", "libx264", "-crf", "8", "-pix_fmt", "yuv420p", str(path)], stdin=subprocess.PIPE)
    p.communicate(b"".join(np.asarray(f, dtype=np.uint8).tobytes() for f in frames))
    return path


def test_flash_limit_counts_only_fast_large_flashes():
    np = pytest.importorskip("numpy")
    m = _mod()
    strobe = np.zeros((60, 8, 8)); strobe[::6] = 1  # 5 white flashes a second, whole frame
    slow = np.zeros((60, 8, 8)); slow[::20] = 1  # under 2 a second
    corner = np.zeros((60, 8, 8)); corner[::6, :2, :2] = 1  # fast but 6 % of the frame
    assert m.flash_warnings(strobe, 30) and "flashes" in m.flash_warnings(strobe, 30)[0]
    assert m.flash_warnings(slow, 30) == [] and m.flash_warnings(corner, 30) == []


def test_loop_command_tells_a_seam_from_a_loop(tmp_path):
    np = pytest.importorskip("numpy")
    x = np.arange(64)
    bar = lambda ph: np.tile(128 + 100 * np.sin((x / 64 + ph) * 2 * np.pi), (64, 1))
    good = _clip(tmp_path / "good.mp4", [bar(i / 60) for i in range(60)])  # one whole cycle
    cut = _clip(tmp_path / "cut.mp4", [bar(i / 60) for i in range(90)])  # a cycle and a half
    code, out = run("loop", good, "--json")
    assert code == 0 and out["seamless"] is True
    code, out = run("loop", cut, "--json")
    assert code == 0 and out["seamless"] is False and abs(out["best_cut"]["frame"] - 60) <= 1
