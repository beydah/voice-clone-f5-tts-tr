"""Static tests for tools/audio_reference_check.py using synthetic WAV files in tmp_path."""
from __future__ import annotations

import array
import importlib.util
import json
import math
import subprocess
import sys
import wave
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
TOOL = Path(__file__).resolve().parents[1] / "tools" / "audio_reference_check.py"


def load():
    spec = importlib.util.spec_from_file_location("audio_reference_check", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def tone(path: Path, seconds: float, amp: float = 0.5, rate: int = 24000, channels: int = 1) -> Path:
    n = int(seconds * rate)
    data = array.array("h", (int(amp * 32767 * math.sin(2 * math.pi * 220 * i / rate)) for i in range(n) for _ in range(channels)))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(data.tobytes())
    return path


def test_recommended_reference_passes(tmp_path):
    res = load().run([tone(tmp_path / "ref.wav", 10)])
    assert res["status"] == "pass" and res["results"][0]["duration_s"] == 10.0
    assert -7 < res["results"][0]["peak_dbfs"] < -5


def test_short_long_and_clipping_fail(tmp_path):
    mod = load()
    assert mod.run([tone(tmp_path / "short.wav", 3)])["status"] == "fail"
    assert mod.run([tone(tmp_path / "long.wav", 26, rate=16000)])["status"] == "fail"
    assert mod.run([tone(tmp_path / "clip.wav", 10, amp=1.0)])["status"] == "fail"


def test_borderline_cases_warn(tmp_path):
    mod = load()
    assert mod.run([tone(tmp_path / "six.wav", 6)])["status"] == "warn"
    assert mod.run([tone(tmp_path / "stereo.wav", 10, channels=2)])["status"] == "warn"
    assert mod.run([tone(tmp_path / "hot.wav", 10, amp=0.95)])["status"] == "warn"


def test_low_sample_rate_fails_and_non_wav_is_skipped(tmp_path):
    mod = load()
    assert mod.run([tone(tmp_path / "lo.wav", 10, rate=8000)])["status"] == "fail"
    bad = tmp_path / "x.wav"
    bad.write_bytes(b"not audio")
    assert mod.run([bad])["results"][0]["level"] == "skipped"


def test_cli_folder_scan_and_missing_target(tmp_path):
    tone(tmp_path / "a.wav", 9)
    tone(tmp_path / "sub" / "b.wav", 11) if (tmp_path / "sub").mkdir() is None else None
    r = subprocess.run([sys.executable, str(TOOL), str(tmp_path), "--json"], capture_output=True, text=True, encoding="utf-8")
    data = json.loads(r.stdout)
    assert r.returncode == 0 and data["checked"] == 2 and data["status"] == "pass"
    r = subprocess.run([sys.executable, str(TOOL), str(tmp_path / "nope.wav"), "--json"], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 1 and json.loads(r.stdout)["status"] == "error"
