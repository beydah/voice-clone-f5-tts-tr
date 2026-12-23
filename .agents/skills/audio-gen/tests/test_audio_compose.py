import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "scripts" / "audio_compose.py"


def run(*args):
    p = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])


def load():
    spec = importlib.util.spec_from_file_location("audio_compose", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_selftest():
    code, out = run("--selftest", "--json")
    assert code == 0 and out["status"] == "ok"



def test_template_specs_are_valid():
    mod = load()
    for name in ("spec.toon", "spec-example-promo-50s.toon"):
        assert mod.validate_spec(mod.read_data(SKILL / "templates" / name)) == []


def test_bad_spec_reports_error_status(tmp_path):
    bad = tmp_path / "bad.toon"
    bad.write_text("duration: 10\nbpm: 300\nprogression[1]: IX\n", encoding="utf-8")
    code, out = run(bad, "--out", tmp_path / "x.wav", "--json")
    assert code == 1 and out["status"] == "error"
    assert any("bpm" in e for e in out["errors"]) and any("IX" in e for e in out["errors"])


def _wav(path, x, sr=48000):
    import wave
    import numpy as np
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(np.stack([x, x], 1), -1, 1) * 32767).astype("<i2").tobytes())


def test_loop_has_no_seam_and_exact_bars(tmp_path):
    np = pytest.importorskip("numpy")
    import wave
    t = np.arange(48000 * 7) / 48000
    _wav(tmp_path / "in.wav", .5 * np.sin(2 * np.pi * 110.3 * t) * (1 - t / 14))  # would click if simply cut
    code, out = run("loop", tmp_path / "in.wav", "--bpm", 120, "--bars", 2, "--out", tmp_path / "loop.wav", "--json")
    assert code == 0 and out["status"] == "ok" and out["seconds"] == 4.0
    with wave.open(str(tmp_path / "loop.wav")) as w:
        assert w.getnframes() == 4 * 48000
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2)[:, 0].astype(float)
    assert abs(x[0] - x[-1]) <= 1.5 * np.abs(np.diff(x)).max()


def test_loop_needs_enough_audio(tmp_path):
    np = pytest.importorskip("numpy")
    _wav(tmp_path / "in.wav", np.zeros(48000))
    code, out = run("loop", tmp_path / "in.wav", "--length", 4, "--out", tmp_path / "l.wav", "--json")
    assert code == 1 and "needs" in out["error"]


def test_repeated_sfx_vary_and_bells_stay_in_key():
    mod = load()
    cues = mod.vary_sfx([{"t": i, "kind": k, "gain": .06} for i, k in enumerate(["tock", "tock", "tock", "bell", "bell"])])
    tocks, bells = cues[:3], cues[3:]
    assert tocks[0].get("freq", 1300) == 1300 and tocks[0]["gain"] == .06
    assert len({c["freq"] for c in tocks}) == 3 and all(c["gain"] <= .06 for c in cues)
    assert all("freq" not in c for c in bells) and bells[1]["gain"] < .06
    assert mod.vary_sfx([{"t": 0, "kind": "tock", "freq": 900}, {"t": 1, "kind": "tock", "freq": 900, "vary": False}])[1]["freq"] == 900


def test_loop_reports_whether_the_seam_is_audible(tmp_path):
    np = pytest.importorskip("numpy")
    t = np.arange(48000 * 7) / 48000
    _wav(tmp_path / "in.wav", .5 * np.sin(2 * np.pi * 110.3 * t))
    assert run("loop", tmp_path / "in.wav", "--length", 4, "--out", tmp_path / "a.wav", "--json")[1]["seam_ok"] is True
    assert run("loop", tmp_path / "in.wav", "--length", 4.0023, "--xfade", 0, "--out", tmp_path / "b.wav", "--json")[1]["seam_ok"] is False
