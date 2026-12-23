"""Beat timestamps for a clip: from a tempo (--input) or measured from a music file (--audio)."""
import argparse
import json
import math
import shutil
import subprocess
from pathlib import Path


def _toon():
    """Import the stdlib TOON codec. Lookup order: this skill's scripts/, the sibling
    welcome skill (scripts/_toon.py, always installed), then a parent kit's tools/_toon.py."""
    import importlib.util
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    cands = [os.path.join(here, "_toon.py"),
             os.path.join(os.path.dirname(os.path.dirname(here)), "welcome", "scripts", "_toon.py")]
    d = here
    for _ in range(8):
        cands.append(os.path.join(d, "tools", "_toon.py"))
        d = os.path.dirname(d)
    for cand in cands:
        if os.path.isfile(cand):
            spec = importlib.util.spec_from_file_location("_toon", cand)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise RuntimeError("TOON codec not found: install the welcome skill next to this one.")


def read_data(path):
    """Read a .toon (preferred) or .json input file."""
    text = open(path, encoding="utf-8").read()
    return _toon().loads(text) if str(path).endswith(".toon") else json.loads(text)


def calculate(data):
    bpm, duration = data["bpm"], data["duration"]
    if not (0 < bpm <= 500 and 0 < duration <= 3600):
        raise ValueError("Invalid tempo or duration")
    return [round(i*60/bpm, 5) for i in range(math.ceil(duration*bpm/60))]


def decode(path, sr):
    """Any audio or video file as mono floats, through ffmpeg."""
    import numpy as np
    exe = shutil.which("ffmpeg")
    if not exe:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
    r = subprocess.run([exe, "-nostdin", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True)
    if r.returncode:
        raise ValueError(f"cannot read {Path(path).name}: {r.stderr.decode(errors='replace').strip()[-160:]}")
    return np.frombuffer(r.stdout, np.float32)


def detect(path, low=70, high=180):
    """Tempo and first beat from onset strength. Autocorrelation gives the rough tempo (method after
    rehan-remade/universal-modder, MIT); a comb over the whole track then refines it, because one frame of
    error in the period drifts by whole beats in a minute."""
    import numpy as np
    sr, hop, win = 22050, 256, 1024
    x = decode(path, sr)
    if len(x) < 4 * sr:
        raise ValueError("needs at least 4 seconds of audio")
    if np.abs(x).max() < 1e-3:
        raise ValueError("audio is silent")
    x = x[:180 * sr]
    mag = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x, win)[::hop] * np.hanning(win), axis=1))
    rise = np.maximum(np.diff(np.log1p(30 * mag), axis=0), 0)
    norm = lambda v: (v - v.mean()) / (v.std() + 1e-9)
    flux = norm(norm(rise.sum(1)) + norm(rise[:, :4].sum(1)))  # the kick (under about 80 Hz) decides which half is the beat
    fps, n = sr / hop, len(flux)
    m = 1 << (2 * n).bit_length()
    ac = np.fft.irfft(np.abs(np.fft.rfft(flux, m)) ** 2)[:n]
    lags = np.arange(max(1, int(60 * fps / high)), min(n - 1, int(60 * fps / low) + 1))
    pref = lambda bpm: np.exp(-.5 * (np.log2(bpm / 115) / .9) ** 2)  # mild preference for walking tempo
    rough = 60 * fps / lags[np.argmax(ac[lags] * pref(60 * fps / lags))]

    def comb(bpm):
        period = 60 * fps / bpm
        beats = np.arange(int((n - 1) / period))[:, None] * period
        phase = np.arange(0, period, .5)[None, :]
        return np.interp(np.minimum(beats + phase, n - 1), np.arange(n), flux).mean(0)

    # the rough tempo may be a half, a double or two thirds of the real one: refine each and keep the best supported
    found = [max(np.arange(c * .96, c * 1.04, .1), key=lambda b: comb(b).max()) for c in (rough * k for k in (.5, 2 / 3, 1, 1.5, 2)) if low <= c <= high]
    bpm = max(found, key=lambda b: comb(b).max() * pref(b))
    bpm = max(np.arange(bpm - .1, bpm + .1, .01), key=lambda b: comb(b).max())
    score = comb(bpm)
    first = (int(np.argmax(score)) * .5 + 1 + win / 2 / hop) / fps + .009  # window centre; a window sees an onset 9 ms early (checked on 6 known scores)
    first %= 60 / bpm
    return {"bpm": round(float(bpm), 2), "first_beat": round(float(first), 3), "bar_s": round(240 / float(bpm), 3),
            "seconds": round(len(x) / sr, 2), "strength": round(float(score.max()), 2)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--input", type=Path)
    group.add_argument("--audio", type=Path, help="music or video file: measure bpm and first beat (numpy + ffmpeg)")
    group.add_argument("--selftest", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        if args.audio:
            found = detect(args.audio)
            weak = [] if found["strength"] >= 1 else ["weak pulse: confirm the tempo by ear before cutting on it"]
            print(json.dumps(dict(status="ok", **found, warnings=weak)))
            return 0
        data = {"bpm":120,"duration":2} if args.selftest else read_data(args.input)
        result = calculate(data)
        if args.selftest and result != [0,0.5,1,1.5]:
            raise ValueError("Unexpected result")
        print(json.dumps(dict(status="ok", result=result)))
    except (ArithmeticError, ValueError, TypeError, KeyError, OSError, OverflowError, ImportError) as error:
        print(json.dumps(dict(status="fail", error=str(error))))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
