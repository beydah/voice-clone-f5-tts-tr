"""Check reference WAV files against docs/AUDIO_GUIDELINES.md before voice cloning. Read-only.

Rules (per file):
  * duration: 8-12 s recommended; 5-8 s or 12-25 s warn; under 5 s or over 25 s fail
  * peak level: clipping (peak at full scale) fails; peak above -1.0 dBFS warns
  * channels: mono recommended (stereo warns, `clean_audio.py` downmixes)
  * sample rate: under 16 kHz fails; F5-TTS works at 24 kHz
Only 16-bit PCM WAV is analysed (stdlib `wave`); other files are reported as skipped.
No audio content is printed, only numbers.

Usage:
  python .agents/tools/audio_reference_check.py samples/voice_samples/ref.wav --json
  python .agents/tools/audio_reference_check.py samples --json        # every *.wav below the folder

Exit code: 0 for pass/warn, 1 for fail or error.
"""
from __future__ import annotations

import argparse
import array
import json
import math
import sys
import wave
from pathlib import Path

MIN_FAIL, MIN_OK, MAX_OK, MAX_FAIL = 5.0, 8.0, 12.0, 25.0
PEAK_WARN_DBFS = -1.0
MIN_RATE = 16000


def analyse(path: Path) -> dict:
    res: dict = {"file": path.as_posix(), "level": "pass", "issues": []}

    def flag(level: str, msg: str) -> None:
        res["issues"].append(msg)
        order = {"pass": 0, "warn": 1, "fail": 2}
        if order[level] > order[res["level"]]:
            res["level"] = level

    try:
        with wave.open(str(path), "rb") as w:
            ch, width, rate, frames = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
            raw = w.readframes(frames) if width == 2 else b""
    except (wave.Error, EOFError, OSError) as exc:
        return {"file": path.as_posix(), "level": "skipped", "issues": [f"not a readable PCM WAV: {type(exc).__name__}"]}
    duration = frames / rate if rate else 0.0
    res.update(channels=ch, sample_rate=rate, sample_width_bits=width * 8, duration_s=round(duration, 2))
    if duration < MIN_FAIL or duration > MAX_FAIL:
        flag("fail", f"duration {duration:.1f}s outside {MIN_FAIL:.0f}-{MAX_FAIL:.0f}s")
    elif duration < MIN_OK or duration > MAX_OK:
        flag("warn", f"duration {duration:.1f}s outside recommended {MIN_OK:.0f}-{MAX_OK:.0f}s")
    if rate < MIN_RATE:
        flag("fail", f"sample rate {rate} Hz below {MIN_RATE} Hz")
    if ch != 1:
        flag("warn", f"{ch} channels; mono recommended")
    if width != 2:
        flag("warn", f"{width * 8}-bit samples; peak not measured (16-bit PCM expected)")
        res["peak_dbfs"] = None
        return res
    samples = array.array("h")
    samples.frombytes(raw)
    if sys.byteorder == "big":
        samples.byteswap()
    peak = max((abs(s) for s in samples), default=0)
    peak_dbfs = 20 * math.log10(peak / 32768) if peak else float("-inf")
    res["peak_dbfs"] = round(peak_dbfs, 2) if peak else None
    if peak >= 32767:
        flag("fail", "clipping: peak at full scale")
    elif peak and peak_dbfs > PEAK_WARN_DBFS + 0.05:  # tolerance: -1.0 dBFS normalisation rounds to the sample grid
        flag("warn", f"peak {peak_dbfs:.2f} dBFS above {PEAK_WARN_DBFS} dBFS")
    return res


def run(targets: list[Path]) -> dict:
    files: list[Path] = []
    missing = []
    for t in targets:
        if t.is_dir():
            files.extend(sorted(t.rglob("*.wav")))
        elif t.is_file():
            files.append(t)
        else:
            missing.append(t.as_posix())
    results = [analyse(f) for f in files]
    levels = {r["level"] for r in results}
    if missing or not files:
        status = "error"
    elif "fail" in levels:
        status = "fail"
    elif "warn" in levels:
        status = "warn"
    else:
        status = "pass"
    return {"status": status, "checked": len(results), "missing": missing, "results": results}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check reference WAV files against the audio guidelines (read-only).")
    ap.add_argument("targets", nargs="+", type=Path, help="WAV files or folders")
    ap.add_argument("--json", action="store_true", help="emit JSON")
    a = ap.parse_args(argv)
    res = run(a.targets)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"status: {res['status']} ({res['checked']} files)")
        for r in res["results"]:
            print(f"  {r['level']:7} {r['file']}: {'; '.join(r['issues']) or 'ok'}")
        for m in res["missing"]:
            print(f"  missing {m}")
    return 0 if res["status"] in ("pass", "warn") else 1


if __name__ == "__main__":
    sys.exit(main())
