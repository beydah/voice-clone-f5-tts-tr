#!/usr/bin/env python3
"""audio_compose (audio-gen skill): write a warm advert/promo music bed + in-key SFX from a JSON spec, in code.

No samples, no downloads, no licence questions. numpy + scipy + pedalboard + bundled ffmpeg.

  python audio_compose.py spec.toon --out mix.wav [--video in.mp4 --mux out.mp4] [--lufs -22] --json
  python audio_compose.py loop music.wav --bpm 120 --bars 8 [--start-bars 2] --out loop.wav --json
  python audio_compose.py --selftest --json
Spec (.toon preferred, .json accepted): see templates/spec.toon and references/mix-standards.toon.
"""
import argparse, json, subprocess, sys, wave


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


class _Lazy:
    """Import a heavy module on first attribute use so --selftest/--help work without it."""
    def __init__(self, name):
        self._name = name

    def __getattr__(self, attr):
        import importlib
        return getattr(importlib.import_module(self._name), attr)


np = _Lazy("numpy")
_sig = _Lazy("scipy.signal")

SR = 48000
DEG = [0, 2, 4, 5, 7, 9, 11]
ROMAN = {"I": 0, "II": 1, "III": 2, "IV": 3, "V": 4, "VI": 5, "VII": 6}


def hz(m): return 440 * 2 ** ((m - 69) / 12)
def filt(x, f, kind, o=2): return _sig.sosfilt(_sig.butter(o, f, kind, fs=SR, output="sos"), x)


def chord(root, rn, sevenths=False):
    d = ROMAN[rn.upper()]
    notes = [root + DEG[(d + k) % 7] + 12 * ((d + k) // 7) for k in ((0, 2, 4, 6) if sevenths else (0, 2, 4))]
    return notes


class Track:
    def __init__(self, dur, seed=7):
        self.N = int(dur * SR); self.dur = dur; self.rng = np.random.default_rng(seed)
        self.bus = {k: np.zeros((2, self.N)) for k in ("drums", "bass", "keys", "pad", "lead", "fx")}

    def add(self, bus, x, t, pan=0.0, g=1.0):
        i = int(t * SR)
        if i >= self.N or i < 0: return
        x = x[: self.N - i] * g
        b = self.bus[bus]; b[0, i:i + len(x)] += x * (1 - pan); b[1, i:i + len(x)] += x * (1 + pan)

    # --- warm instruments (no bright raw saws, no chiptune squares) ---
    def epiano(self, m, dur=1.2, bright=1.0):
        n = int(dur * SR); t = np.arange(n) / SR; f = hz(m)
        idx = 0.9 * bright * np.exp(-t / 0.35)
        x = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t)) + 0.25 * np.sin(4 * np.pi * f * t) * np.exp(-t / 0.2)
        x *= np.minimum(1, t / 0.004) * np.exp(-t / (0.9 * dur))
        return filt(x, 3200, "low")

    def pad(self, notes, dur):
        n = int(dur * SR); t = np.arange(n) / SR; x = np.zeros(n)
        for m in notes:
            for c in (-7, 0, 6):
                f = hz(m) * 2 ** (c / 1200); x += 2 * ((t * f) % 1) - 1
        x = filt(x / (3 * len(notes)), 850, "low", 4)
        return x * np.minimum(1, t / 0.9) * np.minimum(1, (dur - t) / 0.7)

    def bass(self, m, dur):
        n = int(dur * SR); t = np.arange(n) / SR; f = hz(m)
        x = np.tanh(1.6 * (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)))
        return filt(x, 320, "low") * np.minimum(1, t / 0.01) * np.minimum(1, (dur - t) / 0.05)

    def kick(self):
        n = int(0.6 * SR); t = np.arange(n) / SR; f = 42 + 70 * np.exp(-t / 0.04)
        return np.tanh(1.3 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-t / 0.28)

    def snare(self):
        n = int(0.35 * SR); t = np.arange(n) / SR
        body = np.sin(2 * np.pi * 185 * t) * np.exp(-t / 0.05)
        noise = filt(self.rng.normal(0, 1, n), [700, 3500], "band") * np.exp(-t / 0.09)
        return 0.6 * body + 0.5 * noise

    def shaker(self):
        n = int(0.09 * SR); t = np.arange(n) / SR
        return filt(self.rng.normal(0, 1, n), [3000, 6500], "band") * np.sin(np.pi * t / t[-1]) ** 2

    def bell(self, m, dur=2.0):
        n = int(dur * SR); t = np.arange(n) / SR; f = hz(m)
        x = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / (dur * d)) for a, r, d in ((1, 1, .5), (.35, 2, .3), (.12, 3.01, .15)))
        return filt(x * np.minimum(1, t / 0.006), 5000, "low")

    def whoosh(self, d=0.6):
        n = int(d * SR); x = self.rng.normal(0, 1, n); t = np.arange(n) / n; y = np.zeros(n)
        for k in range(0, n, 1200):
            fc = 250 + 1500 * np.sin(np.pi * t[k]); y[k:k + 1200] = filt(x[k:k + 1200], [fc, fc * 2], "band")
        return y * np.sin(np.pi * t) ** 2

    def tock(self, f=1300):
        n = int(0.09 * SR); t = np.arange(n) / SR
        return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.3 * t)) * np.exp(-t / 0.014)

    def riser(self, d):
        n = int(d * SR); x = self.rng.normal(0, 1, n); t = np.arange(n) / n; y = np.zeros(n)
        for k in range(0, n, 2400):
            fc = 300 + 3000 * t[k] ** 2; y[k:k + 2400] = filt(x[k:k + 2400], [fc, fc * 1.6], "band")
        return y * t ** 2


def compose(spec):
    from pedalboard import Pedalboard, Reverb, Chorus, Compressor, Limiter, HighpassFilter, LowpassFilter
    dur = float(spec["duration"]); T = Track(dur, spec.get("seed", 7))
    beat = 60 / spec.get("bpm", 80); bar = 4 * beat; root = spec.get("key_root", 48)
    lofi = spec.get("style") == "lofi"
    prog = [chord(root, r, lofi) for r in spec.get("progression", ["I", "V", "vi", "IV"])]
    sw = spec.get("swing", 0.0)  # 0..0.33 of an eighth
    intro = spec.get("groove_from", 8.0); brk = spec.get("break", [dur - 14, dur - 9]); logo = spec.get("logo", dur - 6)
    mel = spec.get("melody", [dur * 0.35, brk[0]]); end = logo - 0.3
    ko = 12 * spec.get("keys_octave", 1); lo = 12 * spec.get("lead_octave", 2)
    drive = spec.get("drive", False); dg = spec.get("drums_gain", 1.0); klp = spec.get("keys_lowpass", 3200)
    b = 0
    while b * bar < end:
        t0 = b * bar; ch = prog[b % len(prog)]
        full = intro <= t0 < brk[0] or brk[1] <= t0 < end
        T.add("pad", T.pad([m for m in ch] + [ch[0] + 12], min(bar + 0.6, end - t0 + 0.6)), t0, 0, 0.55)
        if lofi:
            for pos in (0, 2.5 if full else 2):
                for j, m in enumerate(ch):
                    T.add("keys", filt(T.epiano(m + ko, 2.2, 0.6), klp, "low"), t0 + pos * beat + 0.012 * j, (-.2, .2)[j % 2], 0.2)
        for s in (range(0) if lofi else range(8)):  # eighth-note epiano comp, soft
            if not full and s % 2: continue
            if t0 + s * beat / 2 >= end: break
            m = ch[(0, 1, 2, 1)[s % 4]] + ko
            T.add("keys", filt(T.epiano(m, 1.0, 0.7), klp, "low"), t0 + s * beat / 2, (-.25, .25)[s % 2], 0.22 if full else 0.18)
        if (full or t0 >= brk[1] - bar) and not lofi:
            pat = [(e / 2, 0.5) for e in range(8)] if drive else ((0, 1.5), (1.5, 0.5), (2, 1.5), (3.5, 0.5))
            for pos, ln in pat:
                T.add("bass", T.bass(ch[0] - 12, ln * beat * 0.95), t0 + pos * beat, 0, 0.7)
        if lofi and full:
            sh = lambda e: (e + (sw if int(round(e * 2)) % 2 else 0)) * beat
            for pos, g in ((0, 1.0), (1.75, 0.6), (2.5, 0.85)):
                T.add("drums", T.kick(), t0 + sh(pos), 0, 1.3 * dg * g)
                T.add("bass", T.bass(ch[0] - 12, 0.9 * beat), t0 + sh(pos), 0, 0.9)
            for q in (1, 3): T.add("drums", T.snare(), t0 + q * beat, 0, 0.45 * dg)
            for e in range(8): T.add("drums", T.shaker(), t0 + sh(e / 2), 0.15, 0.06 if e % 2 else 0.09)
        if full and not lofi:
            for q in range(4):
                T.add("drums", T.kick(), t0 + q * beat, 0, dg * (1.0 if q % 2 == 0 or drive else 0.7))
                if q % 2: T.add("drums", T.snare(), t0 + q * beat, 0, 0.28 * dg)
                for e in (0.5,): T.add("drums", T.shaker(), t0 + (q + e) * beat, 0.15, 0.08)
        if mel[0] <= t0 < mel[1]:
            line = spec.get("melody_degrees", [4, 2, 0, 1])
            m = root + lo + DEG[line[b % len(line)] % 7]
            T.add("lead", T.epiano(m, 2.0, 1.0), t0, 0.1, 0.16); T.add("lead", T.epiano(m - 3 if b % 2 else m + 2, 1.2, 1.0), t0 + 2.5 * beat, -0.1, 0.1)
        b += 1
    if spec.get("crackle", 0):
        n = T.N; c = np.zeros(n); idx = T.rng.integers(0, n, int(dur * 40)); c[idx] = T.rng.normal(0, 1, len(idx))
        c = filt(c, [1500, 7000], "band") + 0.15 * filt(T.rng.normal(0, 1, n), 4000, "low") * 0.05
        T.add("fx", c, 0, 0, spec["crackle"])
    T.add("fx", T.riser(2.0), intro - 2.0, 0, 0.08); T.add("fx", T.riser(2.0), logo - 2.0, 0, 0.08)
    fin = prog[0] + [prog[0][0] - 12, prog[0][0] + 12]
    T.add("pad", T.pad(fin, dur - logo + 0.5), logo - 0.05, 0, 0.65); T.add("drums", T.kick(), logo, 0, 1.0)
    for i, m in enumerate(prog[0]): T.add("lead", T.epiano(m + ko, 4.0, 1.0), logo + 0.03 * i, (-.2, 0, .2)[i % 3], 0.14)
    P = lambda x, fx: fx(x.astype(np.float32), SR)
    pad = P(T.bus["pad"], Pedalboard([Chorus(rate_hz=0.3, depth=0.25, mix=0.45)]))
    keys = P(T.bus["keys"], Pedalboard([Chorus(rate_hz=0.5, depth=0.15, mix=0.3)]))
    send = 0.5 * pad + 0.35 * keys + 0.6 * T.bus["lead"] + 0.08 * T.bus["drums"]
    wet = P(send, Pedalboard([Reverb(room_size=0.72, damping=0.65, wet_level=1, dry_level=0, width=1)]))
    m = 0.85 * T.bus["drums"] + spec.get("bass_gain", 0.8) * T.bus["bass"] + keys + 0.75 * pad + T.bus["lead"] + 0.6 * T.bus["fx"] + 0.35 * wet
    t = np.arange(T.N) / SR; m *= np.minimum(1, t / 0.6) * np.minimum(1, (dur - t) / 3.0)
    m = m / (np.abs(m).max() + 1e-9) * 0.7
    m = P(m, Pedalboard([HighpassFilter(28), LowpassFilter(spec.get("master_lowpass", 9500)), Compressor(threshold_db=-18, ratio=2.2, attack_ms=15, release_ms=200), Limiter(threshold_db=-2)]))
    # SFX bus, in key, quiet
    S = Track(dur); S.rng = T.rng
    for c in vary_sfx(spec.get("sfx", [])):
        k = c["kind"]; note = root + 24 + DEG[c.get("degree", 0) % 7] + 12 * c.get("octave", 0)
        x = {"bell": lambda: T.bell(note, c.get("len", 1.2)), "tock": lambda: T.tock(c.get("freq", 1300)),
             "whoosh": lambda: T.whoosh(c.get("len", 0.6))}[k]()
        S.add("fx", x, c["t"], c.get("pan", 0), c.get("gain", 0.06))
    sfx = P(S.bus["fx"], Pedalboard([Reverb(room_size=0.5, wet_level=0.25, dry_level=1)]))
    mg = 10 ** (spec.get("music_gain_db", 0) / 20); sg = 10 ** (spec.get("sfx_gain_db", 0) / 20)
    mix = m * mg + sfx * sg
    return mix / (np.abs(mix).max() + 1e-9) * 0.89


TAKES = ((0, 0), (-.7, -1.5), (.5, -.6), (-.3, -2), (.9, -1), (-1, -.3), (.2, -1.8))  # semitones, dB


def vary_sfx(cues):
    """Repeats of a kind get another pitch and a slightly lower level, so rows of tocks do not sound like a machine gun.
    The first take is as written, bells only change level (they are in key), and `vary: false` switches it off."""
    used, out = {}, []
    for c in cues:
        c, k = dict(c), c.get("kind")
        i = used.get(k, 0)
        used[k] = i + 1
        if c.pop("vary", True) and k in SFX_KINDS:
            semi, db = TAKES[i % len(TAKES)]
            c["gain"] = c.get("gain", .06) * 10 ** (db / 20)
            if k == "tock":
                c["freq"] = c.get("freq", 1300) * 2 ** (semi / 12)
            elif k == "whoosh":
                c["len"] = c.get("len", .6) * 2 ** (-semi / 12)
        out.append(c)
    return out


def make_loop(x, start, length, xfade=.5, sr=SR):
    """Cut [start, start + length) and fold what follows the cut into the head with an equal-power crossfade, so the
    end runs into the beginning. After htdt/godogen loop_audio.py (MIT)."""
    s, n = int(round(start * sr)), int(round(length * sr))
    f = min(int(xfade * sr), n // 2)
    if s + n + f > x.shape[1]:
        raise ValueError(f"needs {(s + n + f) / sr:.2f} s of audio, the file has {x.shape[1] / sr:.2f} s: shorten the loop or start earlier")
    y, t = x[:, s:s + n].copy(), np.linspace(0, 1, f)
    y[:, :f] = x[:, s:s + f] * np.sqrt(t) + x[:, s + n:s + n + f] * np.sqrt(1 - t)
    return y


def loop_main(argv):
    ap = argparse.ArgumentParser(prog="audio_compose.py loop", description="Cut a seamless loop out of a music or ambience file.")
    ap.add_argument("input"); ap.add_argument("--out", required=True)
    ap.add_argument("--bpm", type=float, help="tempo (beat_grid.py --audio measures it)"); ap.add_argument("--bars", type=int)
    ap.add_argument("--length", type=float); ap.add_argument("--start", type=float, default=0.0); ap.add_argument("--start-bars", type=int, default=0)
    ap.add_argument("--xfade", type=float, default=.5); ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        bar = 240 / a.bpm if a.bpm else 0
        length = a.bars * bar if a.bars and bar else a.length
        if not length or length <= 0:
            raise ValueError("give --length, or --bpm with --bars")
        r = subprocess.run([ffmpeg(), "-nostdin", "-v", "error", "-i", a.input, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True)
        if r.returncode:
            raise ValueError("cannot read the input: " + r.stderr.decode(errors="replace").strip()[-160:])
        x = np.frombuffer(r.stdout, np.float32).reshape(-1, 2).T
        y = make_loop(x, a.start + a.start_bars * bar, length, a.xfade)
        write(a.out, y)
        res = {"status": "ok", "wav": a.out, "start": round(a.start + a.start_bars * bar, 3), "seconds": round(y.shape[1] / SR, 3),
               "seam": round(float(np.abs(y[:, 0] - y[:, -1]).max()), 4),
               "seam_ok": bool(np.abs(y[:, 0] - y[:, -1]).max() <= max(1.5 * np.abs(np.diff(y)).max(), .002))}
    except (ValueError, OSError, ImportError) as e:
        res = {"status": "error", "error": f"{type(e).__name__}: {e}"}
    print(json.dumps(res))
    return 0 if res["status"] == "ok" else 1


def write(path, x):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x.T, -1, 1) * 32767).astype("<i2").tobytes())


def ffmpeg():
    import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()


def integrated(path):
    import re
    s = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", s); p = re.findall(r"Peak:\s+(-?[\d.inf]+) dBFS", s)
    return float(i[-1]), (float(p[-1]) if p and p[-1] != "-inf" else None)


SFX_KINDS = ("bell", "tock", "whoosh")


def validate_spec(spec):
    """Pure check of a spec dict; returns a list of problems (empty = valid)."""
    errs = []
    dur = spec.get("duration")
    if not isinstance(dur, (int, float)) or dur <= 0:
        return ["duration must be a positive number"]
    if not 40 <= spec.get("bpm", 80) <= 200:
        errs.append("bpm outside 40..200")
    for rn in spec.get("progression", []):
        if rn.upper() not in ROMAN:
            errs.append(f"unknown roman numeral {rn}")
    for key in ("groove_from", "logo"):
        if key in spec and not 0 <= spec[key] <= dur:
            errs.append(f"{key} outside 0..duration")
    for k in ("break", "melody"):
        if k in spec and not (len(spec[k]) == 2 and 0 <= spec[k][0] < spec[k][1] <= dur):
            errs.append(f"{k} must be [start, end] inside the duration")
    for i, c in enumerate(spec.get("sfx", [])):
        if c.get("kind") not in SFX_KINDS:
            errs.append(f"sfx[{i}] unknown kind {c.get('kind')}")
        if not 0 <= c.get("t", -1) <= dur:
            errs.append(f"sfx[{i}] t outside 0..duration")
    return errs


def selftest():
    """Offline. Pure logic always; a short render only when numpy + scipy (+ pedalboard) are installed."""
    fails, skipped = [], []
    if chord(48, "I") != [48, 52, 55] or chord(48, "vi") != [57, 60, 64]:
        fails.append("chord spelling")
    if abs(hz(69) - 440) > 1e-9:
        fails.append("hz")
    if validate_spec({"duration": 8, "bpm": 80, "progression": ["I", "V"], "sfx": [{"t": 1, "kind": "bell"}]}):
        fails.append("valid spec rejected")
    if not validate_spec({"duration": 8, "progression": ["IX"], "sfx": [{"t": 9, "kind": "pop"}]}):
        fails.append("invalid spec accepted")
    try:
        import numpy, scipy.signal, pedalboard  # noqa: F401
    except ImportError as e:
        skipped.append(f"render ({e.name} not installed)")
    else:
        x = compose({"duration": 8, "bpm": 80, "groove_from": 2, "break": [5, 6], "logo": 6.5,
                     "sfx": [{"t": 1, "kind": "bell"}, {"t": 3, "kind": "tock"}, {"t": 4, "kind": "whoosh"}]})
        if not (x.shape == (2, 8 * SR) and np.sqrt(np.mean(x ** 2)) > 0.01 and np.isfinite(x).all()):
            fails.append("render")
    return {"status": "ok" if not fails else "fail", "selftest": "audio_compose.py", "failures": fails, "skipped": skipped}


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "loop":
        sys.exit(loop_main(sys.argv[2:]))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", nargs="?"); ap.add_argument("--out", default="mix.wav")
    ap.add_argument("--video"); ap.add_argument("--mux"); ap.add_argument("--lufs", type=float, default=-20.0)
    ap.add_argument("--json", action="store_true"); ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        res = selftest()
        print(json.dumps(res)); sys.exit(0 if res["status"] == "ok" else 1)
    if not a.spec: ap.error("spec required")
    spec = read_data(a.spec)
    bad = validate_spec(spec)
    if bad:
        print(json.dumps({"status": "error", "errors": bad})); sys.exit(1)
    write(a.out, compose(spec))
    res = {"status": "ok", "wav": a.out}
    if a.video and a.mux:
        i0, _ = integrated(a.out); g = a.lufs - i0
        subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", a.video, "-i", a.out, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                        "-af", f"volume={g:.2f}dB,alimiter=limit=0.7:level=false", "-c:a", "aac", "-b:a", "160k",
                        "-movflags", "+faststart", "-shortest", a.mux], check=True)
        res["mp4"] = a.mux; res["lufs"], res["peak_dbfs"] = integrated(a.mux)
    print(json.dumps(res) if a.json else res)


if __name__ == "__main__":
    main()
