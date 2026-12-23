import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "scripts" / "beat_grid.py"


def run(*args):
    p = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])


def load():
    spec = importlib.util.spec_from_file_location("beat_grid", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_selftest():
    code, out = run("--selftest", "--json")
    assert code == 0 and out["status"] == "ok"



def test_toon_input(tmp_path):
    f = tmp_path / "g.toon"
    f.write_text("bpm: 60\nduration: 3\n", encoding="utf-8")
    code, out = run("--input", f, "--json")
    assert code == 0 and out == {"status": "ok", "result": [0.0, 1.0, 2.0]}


def test_invalid_tempo_fails(tmp_path):
    f = tmp_path / "g.json"
    f.write_text('{"bpm": 0, "duration": 3}', encoding="utf-8")
    code, out = run("--input", f, "--json")
    assert code == 1 and out["status"] == "fail"


def _clicks(path, bpm, first, seconds=16, sr=22050):
    np = pytest.importorskip("numpy")
    import wave
    x = np.random.default_rng(1).normal(0, .004, int(seconds * sr))
    t = np.arange(int(.05 * sr)) / sr
    hit = np.sin(2 * np.pi * 180 * t) * np.exp(-t / .012)
    k = first
    while k < seconds - .1:
        i = int(k * sr); x[i:i + len(hit)] += .8 * hit; k += 60 / bpm
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    return path


@pytest.mark.parametrize("bpm,first", [(123.0, .37), (92.5, .1)])
def test_detects_tempo_and_first_beat_from_audio(tmp_path, bpm, first):
    code, out = run("--audio", _clicks(tmp_path / "a.wav", bpm, first), "--json")
    assert code == 0 and abs(out["bpm"] - bpm) < .3
    assert abs(out["first_beat"] - first) < .03 and abs(out["bar_s"] - 240 / out["bpm"]) < .01


def test_silent_audio_is_refused(tmp_path):
    np = pytest.importorskip("numpy")
    import wave
    with wave.open(str(tmp_path / "s.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050); w.writeframes(b"\0\0" * 22050 * 4)
    code, out = run("--audio", tmp_path / "s.wav", "--json")
    assert code == 1 and out["status"] == "fail"
