"""video-gen audio: synthesize a music bed + sound effects in code (numpy), or mix external files.

cues.json:
  {"duration": 15, "bpm": 100, "mood": "upbeat|calm|cinematic|none",
   "sfx": [{"t": 0.0, "type": "rise"}, {"t": 1.2, "type": "whoosh"}, {"t": 3.0, "type": "hit"}],
   "files": [{"path": "voice.wav", "t": 0.5, "gain": 1.0}],     # optional external audio (wav)
   "duck": 0.35}                                                  # bed gain while files play
SFX types: whoosh, hit, click, pop, rise, chime, tick, swoosh_down.

Usage: python motion_audio.py cues.json --out audio.wav [--json]
       python motion_audio.py --tts "text" --out voice.wav [--voice NAME] [--rate 0] [--json]
         (EXPERIMENTAL Windows System.Speech voice-over; only when the user explicitly asks)
       python motion_audio.py --tts-voices --json
       python motion_audio.py --selftest --json
"""
import argparse, json, platform, subprocess, sys, wave
from pathlib import Path


class _LazyNumpy:
    """Import numpy on first use so --selftest and --help work without it."""
    def __getattr__(self, name):
        import numpy
        return getattr(numpy, name)


np = _LazyNumpy()
SFX_TYPES = ("whoosh", "hit", "click", "pop", "rise", "chime", "tick", "swoosh_down")
MOODS = ("upbeat", "calm", "cinematic", "none")

SR = 44100


def env(n, a=.01, r=.2):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(r, 1e-4))
    return e


def noise(n, seed=0):
    return np.random.default_rng(seed).standard_normal(n)


def lowpass(x, k):
    k = max(1, int(k))
    return np.convolve(x, np.ones(k) / k, mode="same")


def sfx(kind, seed=0):
    if kind == "whoosh":
        n = int(SR * .55); t = np.arange(n) / SR
        x = noise(n, seed); x = lowpass(x, 6) - lowpass(x, 60)
        return .55 * x * np.sin(np.pi * t / t[-1]) ** 2
    if kind == "swoosh_down":
        n = int(SR * .45); t = np.arange(n) / SR
        return .35 * np.sin(2 * np.pi * (900 * t - 700 * t * t / .9)) * np.exp(-t * 6)
    if kind == "hit":
        n = int(SR * .5); t = np.arange(n) / SR
        body = np.sin(2 * np.pi * (55 + 90 * np.exp(-t * 30)) * t) * np.exp(-t * 7)
        return .9 * body + .15 * noise(n, seed) * np.exp(-t * 60)
    if kind == "click":
        n = int(SR * .04); return .5 * noise(n, seed) * env(n, .0005, .006)
    if kind == "tick":
        n = int(SR * .05); t = np.arange(n) / SR; return .3 * np.sin(2 * np.pi * 2200 * t) * np.exp(-t * 120)
    if kind == "pop":
        n = int(SR * .12); t = np.arange(n) / SR
        return .5 * np.sin(2 * np.pi * (300 + 600 * np.exp(-t * 40)) * t) * np.exp(-t * 35)
    if kind == "chime":
        n = int(SR * 1.2); t = np.arange(n) / SR
        return .25 * sum(np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, d in ((880, 3), (1320, 4), (1760, 5)))
    if kind == "rise":
        n = int(SR * 1.0); t = np.arange(n) / SR
        x = noise(n, seed); x = lowpass(x, 4) - lowpass(x, 30)
        return .35 * x * (t / t[-1]) ** 2 + .12 * np.sin(2 * np.pi * (200 + 600 * t * t) * t) * (t / t[-1])
    raise ValueError(f"unknown sfx {kind}")


def note(f):
    return 440 * 2 ** ((f - 69) / 12)


def bed(dur, bpm, mood, seed=0):
    n = int(SR * dur); t = np.arange(n) / SR; out = np.zeros(n)
    if mood == "none":
        return out
    beat = 60 / bpm
    prog = {"upbeat": [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]],
            "calm": [[50, 57, 62, 65], [46, 53, 58, 62], [43, 50, 55, 58], [45, 52, 57, 61]],
            "cinematic": [[45, 52, 57], [41, 48, 53], [43, 50, 55], [40, 47, 52]]}[mood]
    bar = beat * 4
    for bi in range(int(dur / bar) + 1):
        a, b = int(bi * bar * SR), min(n, int((bi + 1) * bar * SR))
        if a >= n: break
        tt = t[a:b] - t[a]; ch = prog[bi % len(prog)]
        pad = sum(np.sin(2 * np.pi * note(m) * tt) + .3 * np.sin(2 * np.pi * note(m) * 2.003 * tt) for m in ch) / len(ch)
        e = np.minimum(1, tt / .25) * np.minimum(1, (tt[-1] - tt + 1e-3) / .3)
        out[a:b] += (.16 if mood != "cinematic" else .22) * pad * e
        out[a:b] += .12 * np.sin(2 * np.pi * note(ch[0] - 12) * tt) * e  # bass
    if mood == "upbeat":
        for k in range(int(dur / beat) + 1):
            s = int(k * beat * SR)
            if s >= n: break
            kk = sfx("hit", seed)[: int(SR * .25)] * .45
            out[s:s + len(kk)] += kk[: n - s]
            h = int((k + .5) * beat * SR)
            if h < n:
                hh = .08 * noise(int(SR * .05), k) * env(int(SR * .05), .0005, .01)
                out[h:h + len(hh)] += hh[: n - h]
    if mood == "cinematic":
        out += .05 * lowpass(noise(n, seed + 9), 200) * np.sin(np.pi * t / dur)
    fade = np.minimum(1, t / .6) * np.minimum(1, (dur - t) / 1.0)
    return out * fade


def read_wav(path):
    with wave.open(str(path)) as w:
        ch, sw, sr, nf = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = np.frombuffer(w.readframes(nf), dtype={2: np.int16, 4: np.int32}[sw]).astype(np.float64)
        raw /= {2: 32768, 4: 2 ** 31}[sw]
        if ch > 1: raw = raw.reshape(-1, ch).mean(axis=1)
        if sr != SR:
            raw = np.interp(np.arange(int(len(raw) * SR / sr)) * sr / SR, np.arange(len(raw)), raw)
        return raw


def build(cfg, base: Path):
    dur = float(cfg["duration"])
    n = int(SR * dur)
    music = bed(dur, float(cfg.get("bpm", 100)), cfg.get("mood", "calm"), cfg.get("seed", 0))
    fx = np.zeros(n); ext = np.zeros(n)
    for i, c in enumerate(cfg.get("sfx", [])):
        s = sfx(c["type"], i) * float(c.get("gain", 1))
        a = int(float(c["t"]) * SR)
        if c["type"] in ("rise",):
            a -= len(s)  # rise ends on the cue
        a0 = max(0, a); s = s[a0 - a:]
        fx[a0:a0 + len(s)] += s[: max(0, n - a0)]
    for f in cfg.get("files", []):
        x = read_wav(base / f["path"]) * float(f.get("gain", 1))
        a = int(float(f.get("t", 0)) * SR)
        ext[a:a + len(x)] += x[: max(0, n - a)]
    if np.any(ext):
        speech = lowpass(np.abs(ext), 4000) > .01
        music *= np.where(speech, float(cfg.get("duck", .35)), 1.0)
    mix = music * float(cfg.get("music_gain", 1)) + fx * float(cfg.get("sfx_gain", 1)) + ext
    peak = np.max(np.abs(mix)) or 1
    mix = mix / peak * .89  # about -1 dBFS
    return mix


def validate_cues(cfg):
    """Pure check of a cues dict; returns a list of problems (empty = valid)."""
    errs = []
    try:
        dur = float(cfg.get("duration", 0))
    except (TypeError, ValueError):
        return ["duration is not a number"]
    if dur <= 0:
        errs.append("duration must be > 0")
    if cfg.get("mood", "calm") not in MOODS:
        errs.append(f"unknown mood {cfg.get('mood')}")
    for i, c in enumerate(cfg.get("sfx", [])):
        if c.get("type") not in SFX_TYPES:
            errs.append(f"sfx[{i}] unknown type {c.get('type')}")
        if not 0 <= float(c.get("t", -1)) <= dur:
            errs.append(f"sfx[{i}] t outside 0..duration")
    n_whoosh = sum(1 for c in cfg.get("sfx", []) if c.get("type") == "whoosh")
    if dur and n_whoosh > max(1, dur / 2):
        errs.append("too many whooshes (max about one per cut)")
    return errs


def ps_quote(text):
    """Escape a string for a single-quoted PowerShell literal."""
    return text.replace("'", "''")


def _ps(script):
    return subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                          capture_output=True, text=True, encoding="utf-8", errors="ignore")


_PS_PRE = "Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"


def tts(text, out, voice=None, rate=0):
    """EXPERIMENTAL Windows TTS -> WAV. Robotic quality; prefer a recorded voice file."""
    if platform.system() != "Windows":
        return {"status": "error", "error": "TTS is Windows only", "experimental": True}
    out = Path(out).resolve()
    sel = f" $s.SelectVoice('{ps_quote(voice)}');" if voice else ""
    r = _ps(_PS_PRE + sel + f" $s.Rate = {int(rate)}; $s.SetOutputToWaveFile('{ps_quote(str(out))}');"
            f" $s.Speak('{ps_quote(text)}'); $s.Dispose()")
    ok = out.exists() and out.stat().st_size > 1000
    res = {"status": "ok" if ok else "error", "experimental": True, "out": str(out)}
    if not ok:
        res["error"] = r.stderr.strip()[:300]
    return res


def tts_voices():
    if platform.system() != "Windows":
        return {"status": "error", "error": "TTS is Windows only"}
    r = _ps(_PS_PRE + " $s.GetInstalledVoices() | % { $_.VoiceInfo.Name + '|' + $_.VoiceInfo.Culture }")
    voices = [l.split("|") for l in r.stdout.splitlines() if "|" in l]
    return {"status": "ok", "experimental": True, "voices": [{"name": n, "culture": c} for n, c in voices]}


def write_wav(path, x):
    st = np.stack([x, x], axis=1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())


def selftest():
    """Offline. Pure logic always; synthesis + WAV round trip only when numpy is installed."""
    import tempfile
    failures, skipped = [], []
    if validate_cues({"duration": 5, "mood": "calm", "sfx": [{"t": 1, "type": "pop"}]}):
        failures.append("valid cues rejected")
    if not validate_cues({"duration": 5, "mood": "loud", "sfx": [{"t": 9, "type": "boom"}]}):
        failures.append("invalid cues accepted")
    if ps_quote("it's") != "it''s":
        failures.append("PowerShell quoting")
    try:
        import numpy  # noqa: F401
    except ImportError:
        skipped.append("synthesis (numpy not installed)")
    else:
        x = sfx("chime")
        if not len(x) or not np.isfinite(x).all():
            failures.append("chime sfx is empty or non-finite")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "selftest.wav"
            write_wav(out, x)
            if len(read_wav(out)) != len(x):
                failures.append("WAV round trip changed length")
    return {"status": "ok" if not failures else "fail", "selftest": "motion_audio.py",
            "failures": failures, "skipped": skipped}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cues", nargs="?")
    ap.add_argument("--out", default="audio.wav")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true", help="offline self-check (no TTS/network)")
    ap.add_argument("--tts", metavar="TEXT", help="EXPERIMENTAL Windows TTS voice-over to --out")
    ap.add_argument("--tts-voices", action="store_true", help="list installed TTS voices")
    ap.add_argument("--voice")
    ap.add_argument("--rate", type=int, default=0, help="TTS rate -10..10")
    a = ap.parse_args()
    if a.selftest:
        res = selftest()
        print(json.dumps(res, ensure_ascii=False))
        sys.exit(0 if res["status"] == "ok" else 1)
    if a.tts_voices:
        res = tts_voices()
    elif a.tts:
        res = tts(a.tts, a.out if a.out != "audio.wav" else "voice.wav", a.voice, a.rate)
    elif not a.cues:
        res = {"status": "ok", "sfx": list(SFX_TYPES), "moods": list(MOODS)}
    else:
        try:
            p = Path(a.cues).resolve()
            cfg = json.loads(p.read_text(encoding="utf-8"))
            bad = validate_cues(cfg)
            if bad:
                raise ValueError("; ".join(bad))
            x = build(cfg, p.parent)
            out = Path(a.out) if Path(a.out).is_absolute() else p.parent / a.out
            write_wav(out, x)
            res = {"status": "ok", "out": str(out), "seconds": round(len(x) / SR, 2), "sfx": len(cfg.get("sfx", []))}
        except Exception as e:
            res = {"status": "error", "error": f"{type(e).__name__}: {e}"}
    print(json.dumps(res, ensure_ascii=False))
    sys.exit(0 if res["status"] == "ok" else 1)


if __name__ == "__main__":
    main()
