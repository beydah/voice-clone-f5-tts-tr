#!/usr/bin/env python3
"""transcribe (video-edit skill): speech -> word-timed JSON (+ SRT) with faster-whisper, locally on CPU.

  python transcribe.py raw.mp4 --out work/raw --language en --json      -> work/raw.json, work/raw.srt
  python transcribe.py raw.mp4 --model medium --language de --prompt "Proper Noun, Brand" --json
  python transcribe.py --selftest --json                                 (offline, stdlib)

Requires `pip install faster-whisper` (downloads the model on first use; ask the user first) and ffmpeg
(PATH or imageio-ffmpeg). English-only models end in `.en`; other languages need a multilingual model.
Word times drift about 0.2 s: keep ~1 s margins when cutting and re-check neighbours.
Output JSON: {"segments": [{"start", "end", "text", "words": [{"w", "start", "end", "p"}]}], "low_confidence_words"}.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from subtitles import chunk_words, load_words, to_srt  # noqa: E402


def find_ffmpeg() -> str | None:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def pick_model(model: str | None, language: str) -> str:
    if model:
        if model.endswith(".en") and language != "en":
            raise ValueError(f"model {model} is English-only; use a multilingual model for '{language}'")
        return model
    return "medium.en" if language == "en" else "medium"


def low_confidence(segments: list[dict], threshold: float = 0.5) -> list[dict]:
    return [w for s in segments for w in s.get("words", []) if w.get("p", 1.0) < threshold]


def transcribe(video: Path, model: str, language: str, prompt: str | None, model_dir: str | None) -> dict:
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return {"status": "error", "error": "faster-whisper not installed (pip install faster-whisper)"}
    ff = find_ffmpeg()
    if not ff or not video.exists():
        return {"status": "error", "error": "ffmpeg or input missing"}
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / "a.wav"
        subprocess.run([ff, "-nostdin", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", "-y", str(wav)], check=True)
        m = WhisperModel(model, device="cpu", compute_type="int8", download_root=model_dir)
        segs, info = m.transcribe(str(wav), language=language, word_timestamps=True, beam_size=5,
                                  initial_prompt=prompt, vad_filter=True)
        segments = [{"start": round(s.start, 3), "end": round(s.end, 3), "text": s.text.strip(),
                     "words": [{"w": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3),
                                "p": round(w.probability, 3)} for w in (s.words or [])]} for s in segs]
    return {"status": "ok", "model": model, "language": language, "duration": round(info.duration, 2),
            "segments": segments, "low_confidence_words": low_confidence(segments)}


def selftest() -> dict:
    fails = []
    if pick_model(None, "en") != "medium.en" or pick_model(None, "tr") != "medium":
        fails.append("pick_model defaults")
    try:
        pick_model("small.en", "de")
        fails.append("English-only model accepted for German")
    except ValueError:
        pass
    segs = [{"start": 0, "end": 1, "text": "hi there", "words": [{"w": "hi", "start": 0, "end": 0.4, "p": 0.9},
                                                                  {"w": "there", "start": 0.5, "end": 1, "p": 0.3}]}]
    if [w["w"] for w in low_confidence(segs)] != ["there"]:
        fails.append("low_confidence")
    if "hi there" not in to_srt(chunk_words(load_words({"segments": segs}))):
        fails.append("srt from segments")
    return {"status": "ok" if not fails else "fail", "selftest": "transcribe.py", "failures": fails}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path, nargs="?")
    ap.add_argument("--out", type=Path, help="write <out>.json and <out>.srt")
    ap.add_argument("--language", default="en")
    ap.add_argument("--model", help="faster-whisper model (default medium.en for en, medium otherwise)")
    ap.add_argument("--model-dir", help="model cache folder")
    ap.add_argument("--prompt", help="proper nouns / context to bias recognition")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        res = selftest()
    elif not a.video:
        res = {"status": "error", "error": "video path required"}
    else:
        try:
            res = transcribe(a.video, pick_model(a.model, a.language), a.language, a.prompt, a.model_dir)
        except (ValueError, OSError, subprocess.CalledProcessError) as e:
            res = {"status": "error", "error": f"{type(e).__name__}: {e}"}
        if res["status"] == "ok" and a.out:
            a.out.parent.mkdir(parents=True, exist_ok=True)
            a.out.with_suffix(".json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
            a.out.with_suffix(".srt").write_text(to_srt(chunk_words(load_words(res))), encoding="utf-8")
            res = {k: v for k, v in res.items() if k != "segments"} | {"json": str(a.out.with_suffix(".json"))}
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
