"""video-gen audio v6: studio-grade true-stereo 48kHz music beds + tactile SaaS/hardware SFX (SciPy + Pedalboard DSP with numpy fallback).

cues.toon:
  {"duration": 24, "bpm": 120, "mood": "tech|upbeat|calm|cinematic|none",
   "target_rms": 0.14,
   "sfx": [{"t": 0.0, "type": "sub_drop"}, {"t": 4.5, "type": "air_whoosh"}, {"t": 5.2, "type": "glass_tap"}],
   "files": [{"path": "voice.wav", "t": 0.5, "gain": 1.0}],     # optional external audio (wav)
   "duck": 0.35}                                                  # bed gain while files play

SFX types (16):
  whoosh, air_whoosh, swoosh_down, hit, sub_drop, bass_swell,
  click, ui_click, glass_tap, mech_switch, tick, pop,
  chime, warm_confirm, shimmer, rise.

Usage: python motion_audio.py cues.toon --out audio.wav [--json]
       python motion_audio.py --tts "text" --out voice.wav [--voice NAME] [--rate 0] [--json]
         (EXPERIMENTAL Windows System.Speech voice-over; only when the user explicitly asks)
       python motion_audio.py --tts-voices --json
       python motion_audio.py reel <reel.html> [...] --out-dir DIR --json   (score for the reel pipeline)
       python motion_audio.py --selftest --json
"""
import argparse
import json
import platform
import re
import subprocess
import sys
import wave
from pathlib import Path

def _toon_codec():
    """TOON codec shared with the sibling welcome skill (welcome/scripts/_toon.py)."""
    here = Path(__file__).resolve().parent
    for folder in (here, here.parents[1] / "welcome" / "scripts", *(p / "tools" for p in here.parents)):
        if (folder / "_toon.py").is_file():
            sys.path.insert(0, str(folder))
            try:
                import _toon
                return _toon
            finally:
                sys.path.pop(0)
    raise RuntimeError("TOON codec not found: install the welcome skill next to this one.")


def read_data(path):
    """Read a .toon or .json data file into Python objects."""
    p = Path(path)
    txt = p.read_text(encoding="utf-8-sig")
    return json.loads(txt) if p.suffix.lower() == ".json" else _toon_codec().loads(txt)


def project_file(proj, stem):
    """<proj>/<stem>.toon when present, else the legacy <stem>.json."""
    toon, legacy = Path(proj) / f"{stem}.toon", Path(proj) / f"{stem}.json"
    return legacy if legacy.exists() and not toon.exists() else toon



class _LazyNumpy:
    """Import numpy on first use so --selftest and --help work without it."""
    def __getattr__(self, name):
        import numpy
        return getattr(numpy, name)


np = _LazyNumpy()

SFX_TYPES = (
    "whoosh",
    "air_whoosh",
    "swoosh_down",
    "hit",
    "sub_drop",
    "bass_swell",
    "click",
    "ui_click",
    "glass_tap",
    "mech_switch",
    "tick",
    "pop",
    "chime",
    "warm_confirm",
    "shimmer",
    "rise",
)
MOODS = ("upbeat", "calm", "cinematic", "tech", "none")

SR = 48000


def _try_scipy():
    try:
        from scipy import signal
        return signal
    except Exception:
        return None


def _try_pedalboard():
    try:
        import pedalboard
        return pedalboard
    except Exception:
        return None


def env(n, a=0.01, r=0.2):
    t = np.arange(n) / SR
    return np.minimum(1.0, t / max(a, 1e-4)) * np.exp(-t / max(r, 1e-4))


def noise(n, seed=0):
    return np.random.default_rng(seed).standard_normal(n)


def pink_noise(n, seed=0):
    """True 1/f spectral pink noise — warm and organic without harsh digital fizz."""
    x = noise(n, seed)
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    scale = 1.0 / np.maximum(freqs, 20.0) ** 0.5
    scale[0] = 0.0
    y = np.fft.irfft(spec * scale, n=n)
    return y / (np.std(y) + 1e-9)


def brown_noise(n, seed=0):
    """True 1/f^2 spectral brown noise — deep air foundation."""
    x = noise(n, seed)
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    scale = 1.0 / np.maximum(freqs, 24.0)
    scale[0] = 0.0
    y = np.fft.irfft(spec * scale, n=n)
    return y / (np.std(y) + 1e-9)


def lowpass(x, k, passes=2):
    """Fallback boxcar lowpass (kept for pure-numpy compatibility)."""
    k = max(1, int(k))
    y = x
    ker = np.ones(k) / k
    for _ in range(passes):
        y = np.convolve(y, ker, mode="same")
    return y


def butter_filter(x, cutoff, btype="low", order=2):
    """Zero-artifact Butterworth filter via SciPy (falls back to numpy boxcar)."""
    sig = _try_scipy()
    nyq = SR * 0.5
    if sig is None:
        if btype == "high":
            k = max(2, int(SR / max(cutoff, 40.0) * 0.45))
            return x - lowpass(x, k)
        if btype == "band" and isinstance(cutoff, (tuple, list)):
            k_hi = max(2, int(SR / max(cutoff[1], 80.0) * 0.45))
            k_lo = max(k_hi + 2, int(SR / max(cutoff[0], 30.0) * 0.45))
            return lowpass(x, k_hi) - lowpass(x, k_lo)
        k = max(1, int(SR / max(float(cutoff), 40.0) * 0.45))
        return lowpass(x, k)

    if btype == "band":
        lo = max(20.0, min(float(cutoff[0]), nyq * 0.94))
        hi = max(lo + 30.0, min(float(cutoff[1]), nyq * 0.97))
        sos = sig.butter(order, [lo / nyq, hi / nyq], btype="band", output="sos")
    else:
        fc = max(20.0, min(float(cutoff), nyq * 0.96))
        sos = sig.butter(order, fc / nyq, btype=btype, output="sos")
    return sig.sosfilt(sos, x)


def sweep_bandpass(x, f_curve, bandwidth_ratio=0.65, order=2):
    """Smooth time-varying resonant bandpass sweep using overlap-add Hann windows."""
    n = len(x)
    win = 1024
    hop = 256
    if n < win:
        fc = float(np.mean(f_curve))
        lo = max(35.0, fc * (1.0 - bandwidth_ratio * 0.5))
        hi = min(SR * 0.46, fc * (1.0 + bandwidth_ratio * 0.7))
        return butter_filter(x, (lo, hi), btype="band", order=order)

    hann = np.hanning(win)
    out = np.zeros(n, dtype=np.float64)
    norm = np.zeros(n, dtype=np.float64)
    for start in range(0, n, hop):
        end = min(n, start + win)
        seg = np.zeros(win, dtype=np.float64)
        seg[: end - start] = x[start:end]
        fc = float(f_curve[min(n - 1, start + (end - start) // 2)])
        lo = max(35.0, fc * (1.0 - bandwidth_ratio * 0.45))
        hi = min(SR * 0.46, fc * (1.0 + bandwidth_ratio * 0.85))
        filt = butter_filter(seg, (lo, hi), btype="band", order=order)
        w = hann[: end - start]
        out[start:end] += filt[: end - start] * w
        norm[start:end] += w
    return out / np.maximum(norm, 1e-6)


def saturate_tape(x, drive=1.6):
    """Warm asymmetric analog tape saturation (adds audible 2nd/3rd harmonics for small speakers)."""
    d = max(0.2, float(drive))
    y = np.tanh(x * d + 0.08 * (x * d) ** 2) - np.tanh(0.08 * (x * d) ** 2) * 0.15
    return y / np.tanh(d)


def apply_pedalboard(stereo, effects):
    """Run stereo (2, N) float64 through Spotify Pedalboard effects chain (no-op fallback if absent)."""
    pb = _try_pedalboard()
    if pb is None or not effects:
        return stereo
    board = pb.Pedalboard(effects)
    buf = np.ascontiguousarray(stereo.astype(np.float32))
    processed = board(buf, SR)
    return processed.astype(np.float64)


def add_room_tail(stereo, room_size=0.22, wet=0.18, damping=0.65, tail_sec=0.35):
    """Append clean silence pad so reverb tails never truncate abruptly."""
    pb = _try_pedalboard()
    if pb is None:
        return stereo
    pad = np.zeros((2, int(SR * tail_sec)), dtype=np.float64)
    ext = np.concatenate([stereo, pad], axis=1)
    return apply_pedalboard(
        ext,
        [pb.Reverb(room_size=room_size, damping=damping, wet_level=wet, dry_level=1.0 - wet * 0.3, width=0.85)],
    )


def mid_side_tighten(stereo, mono_below_hz=110.0):
    """Keep sub-bass dead-center mono while preserving crisp stereo width above cutoff."""
    mid = 0.5 * (stereo[0] + stereo[1])
    side = 0.5 * (stereo[0] - stereo[1])
    side_clean = butter_filter(side, mono_below_hz, btype="high", order=2)
    return np.stack([mid + side_clean, mid - side_clean], axis=0)


def pan_stereo(mono, pan=0.0):
    """Equal-power stereo panning (-1.0 left .. 0.0 center .. +1.0 right). Returns shape (2, N)."""
    p = max(-1.0, min(1.0, float(pan)))
    ang = (p + 1.0) * (np.pi / 4.0)
    return np.stack([mono * np.cos(ang), mono * np.sin(ang)], axis=0)


def pan_dynamic(mono, pan_curve):
    """Time-varying equal-power stereo Doppler pan."""
    p = np.clip(pan_curve, -1.0, 1.0)
    ang = (p + 1.0) * (np.pi / 4.0)
    return np.stack([mono * np.cos(ang), mono * np.sin(ang)], axis=0)


def sfx(kind, seed=0, pan=0.0):
    """Synthesize a studio-grade stereo SFX array of shape (2, N)."""
    pb = _try_pedalboard()

    if kind == "whoosh":
        n = int(SR * 0.58)
        t = np.arange(n) / SR
        u = t / t[-1]
        src = 0.72 * pink_noise(n, seed) + 0.45 * brown_noise(n, seed + 17)
        swell = (np.sin(np.pi * u) ** 1.7) * np.minimum(1.0, u / 0.14)
        f_curve = 180.0 + 2600.0 * (np.sin(np.pi * u) ** 1.35)
        swept = sweep_bandpass(src, f_curve, bandwidth_ratio=0.75, order=2)
        sub_air = 0.25 * butter_filter(brown_noise(n, seed + 33), 240.0, btype="low") * swell
        mono = saturate_tape((0.85 * swept + sub_air) * swell, drive=1.3)
        pan_curve = np.linspace(-0.48, 0.48, n) + float(pan) * 0.4
        st = pan_dynamic(mono * 0.62, pan_curve)
        return add_room_tail(st, room_size=0.28, wet=0.16, damping=0.6, tail_sec=0.25)

    if kind == "air_whoosh":
        n = int(SR * 0.44)
        t = np.arange(n) / SR
        u = t / t[-1]
        src = pink_noise(n, seed + 7)
        swell = np.sin(np.pi * u) ** 1.85
        f_curve = 420.0 + 3900.0 * (np.sin(np.pi * u) ** 1.2)
        swept = sweep_bandpass(src, f_curve, bandwidth_ratio=0.55, order=2)
        shimmer_tone = 0.06 * np.sin(2 * np.pi * (880.0 + 440.0 * u) * t) * swell
        pan_curve = np.linspace(-0.55, 0.55, n) + float(pan) * 0.35
        st = pan_dynamic((0.78 * swept + shimmer_tone) * swell * 0.58, pan_curve)
        return add_room_tail(st, room_size=0.34, wet=0.20, damping=0.55, tail_sec=0.24)

    if kind == "swoosh_down":
        n = int(SR * 0.46)
        t = np.arange(n) / SR
        u = t / t[-1]
        f = 1350.0 * np.exp(-t * 5.2) + 115.0
        ph = 2 * np.pi * np.cumsum(f) / SR
        tone = 0.30 * np.sin(ph) * np.exp(-t * 6.0)
        air = sweep_bandpass(pink_noise(n, seed), 2400.0 * np.exp(-t * 4.5) + 220.0, 0.7) * np.exp(-t * 5.0)
        st = pan_dynamic((tone + 0.48 * air) * np.minimum(1.0, u / 0.04) * 0.65, np.linspace(0.35, -0.35, n) + pan)
        return add_room_tail(st, room_size=0.24, wet=0.16, tail_sec=0.22)

    if kind == "hit":
        n = int(SR * 0.52)
        t = np.arange(n) / SR
        f = 46.0 + 130.0 * np.exp(-t * 32.0)
        ph = 2 * np.pi * np.cumsum(f) / SR
        attack = np.minimum(1.0, t / 0.0025)
        body = np.sin(ph) * attack * np.exp(-t * 7.2)
        mid_thump = 0.28 * np.sin(2 * np.pi * 175.0 * t) * np.exp(-t * 42.0)
        snap = 0.22 * butter_filter(pink_noise(n, seed), (900.0, 4800.0), btype="band") * np.exp(-t * 75.0)
        mono = butter_filter(saturate_tape(0.9 * body + mid_thump + snap, drive=1.85), 28.0, btype="high")
        st = pan_stereo(mono * 0.85, pan * 0.2)
        return mid_side_tighten(add_room_tail(st, room_size=0.26, wet=0.14, damping=0.72, tail_sec=0.26))

    if kind == "sub_drop":
        n = int(SR * 1.25)
        t = np.arange(n) / SR
        f = 37.0 + 68.0 * np.exp(-t * 6.8)
        ph = 2 * np.pi * np.cumsum(f) / SR
        attack = np.minimum(1.0, t / 0.006)
        body = np.sin(ph) * attack * np.exp(-t * 2.45)
        harm = 0.22 * np.sin(2.0 * ph + 0.15) * attack * np.exp(-t * 5.2)
        wood = 0.20 * np.sin(2 * np.pi * 115.0 * t) * np.exp(-t * 45.0)
        air_impact = 0.18 * butter_filter(pink_noise(n, seed), (180.0, 2200.0), btype="band") * np.exp(-t * 30.0)
        mono = butter_filter(saturate_tape(0.95 * body + harm + wood + air_impact, drive=1.9), 28.0, btype="high")
        st = np.stack([mono * 0.90, mono * 0.90], axis=0)
        return mid_side_tighten(add_room_tail(st, room_size=0.38, wet=0.14, damping=0.75, tail_sec=0.38))

    if kind == "bass_swell":
        n = int(SR * 1.1)
        t = np.arange(n) / SR
        u = t / t[-1]
        f = 48.0 + 25.0 * (u ** 2.2)
        ph = 2 * np.pi * np.cumsum(f) / SR
        saw_warm = np.sin(ph) + 0.42 * np.sin(2 * ph) + 0.18 * np.sin(3 * ph)
        sw = (u ** 2.1) * np.minimum(1.0, (1.0 - u) / 0.08)
        air = sweep_bandpass(pink_noise(n, seed + 5), 140.0 + 1800.0 * (u ** 2.3), 0.7) * sw
        mono = butter_filter(saturate_tape(0.55 * saw_warm * sw + 0.35 * air, drive=1.6), 28.0, btype="high")
        st = pan_dynamic(mono * 0.72, np.linspace(-0.22, 0.22, n))
        return mid_side_tighten(add_room_tail(st, room_size=0.42, wet=0.22, tail_sec=0.32))

    if kind == "click":
        n = int(SR * 0.045)
        t = np.arange(n) / SR
        thump = 0.55 * np.sin(2 * np.pi * (520.0 * np.exp(-t * 180.0) + 140.0) * t) * np.exp(-t * 140.0)
        snap = 0.45 * butter_filter(pink_noise(n, seed), (1800.0, 7500.0), btype="band") * np.exp(-t * 210.0)
        st = pan_stereo(saturate_tape(thump + snap, 1.35) * 0.68, pan)
        return add_room_tail(st, room_size=0.12, wet=0.12, tail_sec=0.08)

    if kind == "ui_click":
        n = int(SR * 0.055)
        t = np.arange(n) / SR
        # Apple/Linear tactile click: 14ms pitched thump + crisp filtered transient + micro-room
        f_thump = 165.0 + 620.0 * np.exp(-t * 220.0)
        ph = 2 * np.pi * np.cumsum(f_thump) / SR
        thump = 0.58 * np.sin(ph) * np.minimum(1.0, t / 0.0008) * np.exp(-t * 135.0)
        f_modal = 2480.0 + (seed % 4) * 240.0
        modal = 0.26 * np.sin(2 * np.pi * f_modal * t) * np.exp(-t * 150.0)
        snap = 0.42 * butter_filter(noise(n, seed), (2600.0, 9000.0), btype="band") * np.exp(-t * 240.0)
        alt_pan = pan if pan != 0.0 else (-0.22 if (seed % 2 == 0) else 0.22)
        st = pan_stereo(saturate_tape(thump + modal + snap, 1.25) * 0.72, alt_pan)
        return add_room_tail(st, room_size=0.14, wet=0.15, damping=0.5, tail_sec=0.12)

    if kind == "glass_tap":
        n = int(SR * 0.14)
        t = np.arange(n) / SR
        # Crystalline inharmonic glass modes + warm wood impulse
        modes = ((2180.0, 1.0, 46.0), (3690.0, 0.58, 62.0), (5840.0, 0.34, 88.0), (8420.0, 0.18, 125.0))
        shift = 1.0 + (seed % 3) * 0.04
        sig_l = sum(a * np.sin(2 * np.pi * (f * shift) * t) * np.exp(-t * d) for f, a, d in modes)
        sig_r = sum(a * np.sin(2 * np.pi * (f * shift * 1.003) * t + 0.15) * np.exp(-t * d) for f, a, d in modes)
        imp = 0.45 * butter_filter(pink_noise(n, seed), (1200.0, 6500.0), btype="band") * np.exp(-t * 320.0)
        body = 0.28 * np.sin(2 * np.pi * 420.0 * t) * np.exp(-t * 110.0)
        attack = np.minimum(1.0, t / 0.0006)
        st = np.stack([(sig_l * 0.38 + imp + body) * attack, (sig_r * 0.38 + imp + body) * attack], axis=0) * 0.68
        if pan != 0.0:
            st = pan_stereo(0.5 * (st[0] + st[1]), pan)
        return add_room_tail(st, room_size=0.26, wet=0.22, damping=0.42, tail_sec=0.22)

    if kind == "mech_switch":
        n = int(SR * 0.09)
        t = np.arange(n) / SR
        # Tactile mechanical detent: crisp downstroke at 0ms + lighter housing snap at 22ms
        d1 = 0.65 * butter_filter(noise(n, seed), (1600.0, 7200.0), btype="band") * np.exp(-t * 280.0)
        h1 = 0.50 * np.sin(2 * np.pi * 430.0 * t) * np.exp(-t * 145.0)
        t2 = np.maximum(0.0, t - 0.022)
        mask2 = (t >= 0.022).astype(np.float64)
        d2 = 0.36 * butter_filter(noise(n, seed + 11), (2200.0, 8600.0), btype="band") * np.exp(-t2 * 310.0) * mask2
        h2 = 0.26 * np.sin(2 * np.pi * 590.0 * t2) * np.exp(-t2 * 165.0) * mask2
        mono = saturate_tape(d1 + h1 + d2 + h2, 1.35) * 0.68
        alt_pan = pan if pan != 0.0 else (-0.18 if (seed % 2 == 0) else 0.18)
        return add_room_tail(pan_stereo(mono, alt_pan), room_size=0.14, wet=0.14, tail_sec=0.10)

    if kind == "tick":
        n = int(SR * 0.06)
        t = np.arange(n) / SR
        tone = (0.45 * np.sin(2 * np.pi * 1950.0 * t) + 0.20 * np.sin(2 * np.pi * 3920.0 * t)) * np.exp(-t * 125.0)
        imp = 0.22 * butter_filter(pink_noise(n, seed), (2400.0, 8000.0), btype="band") * np.exp(-t * 260.0)
        st = pan_stereo((tone + imp) * 0.55, pan if pan != 0.0 else 0.18)
        return add_room_tail(st, room_size=0.16, wet=0.14, tail_sec=0.10)

    if kind == "pop":
        n = int(SR * 0.13)
        t = np.arange(n) / SR
        f = 240.0 + 540.0 * np.exp(-t * 42.0) + 120.0 * (1.0 - np.exp(-t * 95.0))
        ph = 2 * np.pi * np.cumsum(f) / SR
        mono = saturate_tape(np.sin(ph) * np.minimum(1.0, t / 0.002) * np.exp(-t * 30.0), 1.3) * 0.55
        return add_room_tail(pan_stereo(mono, pan), room_size=0.18, wet=0.16, tail_sec=0.14)

    if kind == "chime":
        n = int(SR * 1.35)
        t = np.arange(n) / SR
        atk = np.minimum(1.0, t / 0.006)
        # Warm Rhodes/bell Dm9 triad (D5, A5, E6)
        partials = ((587.33, 0.42, 2.5), (880.0, 0.34, 3.1), (1318.51, 0.24, 3.9), (1760.0, 0.12, 5.2))
        l = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in partials) * atk
        r = sum(a * np.sin(2 * np.pi * (f * 1.0022) * t + 0.25) * np.exp(-t * d) for f, a, d in partials) * atk
        st = np.stack([l, r], axis=0) * 0.62
        if pb is not None:
            st = apply_pedalboard(st, [pb.Chorus(rate_hz=0.8, depth=0.18, mix=0.25)])
        return add_room_tail(st, room_size=0.56, wet=0.30, damping=0.45, tail_sec=0.55)

    if kind == "warm_confirm":
        n = int(SR * 1.05)
        t = np.arange(n) / SR
        # Apple/Linear warm ascending fifth (A4 -> E5) with soft bell overtones
        a1 = np.minimum(1.0, t / 0.005) * np.exp(-t * 4.6)
        n1 = (0.55 * np.sin(2 * np.pi * 440.0 * t) + 0.20 * np.sin(2 * np.pi * 880.0 * t) + 0.08 * np.sin(2 * np.pi * 1320.0 * t)) * a1
        t2 = np.maximum(0.0, t - 0.11)
        m2 = (t >= 0.11).astype(np.float64)
        a2 = np.minimum(1.0, t2 / 0.005) * np.exp(-t2 * 3.4) * m2
        n2_l = (0.58 * np.sin(2 * np.pi * 659.25 * t2) + 0.22 * np.sin(2 * np.pi * 1318.5 * t2) + 0.10 * np.sin(2 * np.pi * 1977.8 * t2)) * a2
        n2_r = (0.58 * np.sin(2 * np.pi * 660.4 * t2 + 0.2) + 0.22 * np.sin(2 * np.pi * 1320.8 * t2) + 0.10 * np.sin(2 * np.pi * 1981.2 * t2)) * a2
        st = np.stack([n1 * 0.65 + n2_l * 0.72, n1 * 0.60 + n2_r * 0.76], axis=0) * 0.62
        return add_room_tail(st, room_size=0.48, wet=0.28, damping=0.45, tail_sec=0.48)

    if kind == "shimmer":
        n = int(SR * 1.55)
        t = np.arange(n) / SR
        swell = np.minimum(1.0, t / 0.16) * np.exp(-t * 1.9)
        notes = (587.33, 739.99, 880.0, 1174.66, 1318.51)
        l = sum(np.sin(2 * np.pi * f * t) for f in notes) / len(notes)
        r = sum(np.sin(2 * np.pi * (f * 1.0032) * t + 0.45) for f in notes) / len(notes)
        air = 0.14 * butter_filter(pink_noise(n, seed + 21), (3200.0, 9500.0), btype="band")
        st = np.stack([(l + air) * swell * 0.40, (r - air) * swell * 0.40], axis=0)
        if pb is not None:
            st = apply_pedalboard(st, [pb.Chorus(rate_hz=0.9, depth=0.28, mix=0.35)])
        return add_room_tail(st, room_size=0.68, wet=0.38, damping=0.35, tail_sec=0.65)

    if kind == "rise":
        n = int(SR * 1.1)
        t = np.arange(n) / SR
        u = t / t[-1]
        air = sweep_bandpass(pink_noise(n, seed), 220.0 + 4200.0 * (u ** 2.3), bandwidth_ratio=0.7) * (u ** 2.2)
        f = 140.0 + 640.0 * (u ** 2.3)
        ph = 2 * np.pi * np.cumsum(f) / SR
        tone = 0.16 * saturate_tape(np.sin(ph), 1.4) * (u ** 1.8)
        st = pan_dynamic((0.68 * air + tone) * 0.65, np.linspace(-0.4, 0.4, n))
        return add_room_tail(st, room_size=0.45, wet=0.24, tail_sec=0.25)

    raise ValueError(f"unknown sfx {kind}")


def note(m):
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


def _warm_pad_chord(ch, tt, detune=1.0025):
    """Band-limited warm poly-synth pad (fundamental + soft 2nd/3rd harmonics)."""
    l = np.zeros_like(tt)
    r = np.zeros_like(tt)
    for m in ch:
        f = note(m)
        l += np.sin(2 * np.pi * f * tt) + 0.28 * np.sin(2 * np.pi * f * 2.0 * tt) + 0.10 * np.sin(2 * np.pi * f * 3.0 * tt)
        r += np.sin(2 * np.pi * f * detune * tt + 0.4) + 0.28 * np.sin(2 * np.pi * f * (2.0 / detune) * tt) + 0.10 * np.sin(2 * np.pi * f * 3.001 * tt)
    l /= len(ch)
    r /= len(ch)
    return butter_filter(l, 1650.0, btype="low"), butter_filter(r, 1650.0, btype="low")


def bed(dur, bpm, mood, seed=0):
    """Synthesize a true-stereo studio music bed of shape (2, N)."""
    n = int(SR * dur)
    t = np.arange(n) / SR
    out = np.zeros((2, n), dtype=np.float64)
    if mood == "none":
        return out
    beat = 60.0 / bpm
    bar = beat * 4.0

    prog = {
        "upbeat":    [[57, 60, 64, 67], [53, 57, 60, 64], [48, 52, 55, 59], [55, 59, 62, 67]],
        "calm":      [[50, 57, 62, 65], [46, 53, 58, 62], [43, 50, 55, 58], [45, 52, 57, 61]],
        "cinematic": [[45, 52, 57, 60], [41, 48, 53, 57], [43, 50, 55, 59], [40, 47, 52, 56]],
        # Dark modern studio tech: Dm9 -> Bbmaj7 -> Fmaj7 -> Csus4
        "tech":      [[50, 57, 60, 64], [46, 53, 57, 62], [48, 53, 57, 60], [48, 55, 60, 62]],
    }[mood]

    for bi in range(int(dur / bar) + 1):
        a, b = int(bi * bar * SR), min(n, int((bi + 1) * bar * SR))
        if a >= n:
            break
        tt = t[a:b] - t[a]
        ch = prog[bi % len(prog)]
        pad_l, pad_r = _warm_pad_chord(ch, tt)
        e = np.minimum(1.0, tt / 0.25) * np.minimum(1.0, (tt[-1] - tt + 1e-3) / 0.30)
        pad_gain = 0.16 if mood == "tech" else (0.22 if mood == "cinematic" else 0.17)
        out[0, a:b] += pad_gain * pad_l * e
        out[1, a:b] += pad_gain * pad_r * e
        bf = note(ch[0] - 12)
        bass = 0.14 * saturate_tape(np.sin(2 * np.pi * bf * tt), 1.3) * e
        out[0, a:b] += bass
        out[1, a:b] += bass

    if mood == "upbeat":
        kick_base = sfx("hit", seed)[:, : int(SR * 0.20)] * 0.40
        for k in range(int(dur / beat) + 1):
            s = int(k * beat * SR)
            if s >= n:
                break
            ln = min(kick_base.shape[1], n - s)
            out[:, s:s + ln] += kick_base[:, :ln]
            h = int((k + 0.5) * beat * SR)
            if h < n:
                hn = min(int(SR * 0.045), n - h)
                hh = 0.075 * butter_filter(pink_noise(hn, k), (5500.0, 12000.0), btype="band") * env(hn, 0.0004, 0.01)
                out[:, h:h + hn] += pan_stereo(hh, 0.28 if k % 2 else -0.28)

    elif mood == "tech":
        # Driving Moog-style 8th bass pulse + crystalline stereo pluck arp + tight studio kick & hats
        step = beat / 2.0
        kick_base = sfx("hit", seed)[:, : int(SR * 0.17)] * 0.36
        for k in range(int(dur / step) + 1):
            s = int(k * step * SR)
            if s >= n:
                break
            bi = int((k * step) // bar)
            ch = prog[bi % len(prog)]
            pn = min(int(SR * step * 0.88), n - s)
            pt = np.arange(pn) / SR
            bf = note(ch[0] - 12)
            raw_pulse = np.sin(2 * np.pi * bf * pt) + 0.35 * np.sin(2 * np.pi * bf * 2.0 * pt) + 0.12 * np.sin(2 * np.pi * bf * 3.0 * pt)
            pulse = 0.18 * butter_filter(saturate_tape(raw_pulse, 1.45), 620.0, btype="low") * np.minimum(1.0, pt / 0.006) * np.exp(-pt * 7.2)
            out[0, s:s + pn] += pulse
            out[1, s:s + pn] += pulse

            # Soft glass/pluck arp alternating L/R with groove accents
            af = note(ch[k % len(ch)] + 12)
            an = min(int(SR * 0.18), n - s)
            at = np.arange(an) / SR
            accent = 1.0 if (k % 4 in (0, 3)) else 0.62
            arp = accent * 0.055 * (np.sin(2 * np.pi * af * at) + 0.25 * np.sin(2 * np.pi * af * 2.0 * at)) * np.minimum(1.0, at / 0.004) * np.exp(-at * 15.0)
            out[:, s:s + an] += pan_stereo(arp, -0.46 if (k % 2 == 0) else 0.46)

            if k % 2 == 0:
                ln = min(kick_base.shape[1], n - s)
                out[:, s:s + ln] += kick_base[:, :ln]
            if k % 2 == 1:
                hn = min(int(SR * 0.036), n - s)
                hh = 0.068 * butter_filter(pink_noise(hn, k), (6200.0, 13500.0), btype="band") * env(hn, 0.0004, 0.0085)
                out[:, s:s + hn] += pan_stereo(hh, 0.32 if (k % 4 == 1) else -0.32)

    elif mood == "cinematic":
        tex = 0.06 * butter_filter(brown_noise(n, seed + 9), (80.0, 650.0), btype="band") * np.sin(np.pi * t / dur)
        out[0] += tex
        out[1] += tex * 0.90

    pb = _try_pedalboard()
    if pb is not None:
        out = apply_pedalboard(
            out,
            [
                pb.HighpassFilter(cutoff_frequency_hz=28.0),
                pb.Reverb(room_size=0.34, damping=0.58, wet_level=0.14, dry_level=0.92, width=0.85),
                pb.Compressor(threshold_db=-16.0, ratio=2.4, attack_ms=12.0, release_ms=140.0),
            ],
        )

    fade = np.minimum(1.0, t / 0.40) * np.minimum(1.0, (dur - t) / 0.90)
    return mid_side_tighten(out * fade)


def read_wav(path):
    """Read WAV into float64 stereo array of shape (2, N) resampled to SR."""
    with wave.open(str(path)) as w:
        ch, sw, sr, nf = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = np.frombuffer(w.readframes(nf), dtype={2: np.int16, 4: np.int32}[sw]).astype(np.float64)
        raw /= {2: 32768.0, 4: float(2 ** 31)}[sw]
        if ch == 1:
            st = np.stack([raw, raw], axis=0)
        else:
            st = raw.reshape(-1, ch)[:, :2].T
        if sr != SR:
            new_n = int(st.shape[1] * SR / sr)
            xs = np.arange(new_n) * (sr / SR)
            xp = np.arange(st.shape[1])
            st = np.stack([np.interp(xs, xp, st[0]), np.interp(xs, xp, st[1])], axis=0)
        return st


def build(cfg, base: Path):
    dur = float(cfg["duration"])
    n = int(SR * dur)
    music = bed(dur, float(cfg.get("bpm", 120)), cfg.get("mood", "calm"), cfg.get("seed", 0))
    fx = np.zeros((2, n), dtype=np.float64)
    ext = np.zeros((2, n), dtype=np.float64)
    sfx_duck = np.ones(n, dtype=np.float64)

    for i, c in enumerate(cfg.get("sfx", [])):
        kind = c["type"]
        s = sfx(kind, i, float(c.get("pan", 0.0))) * float(c.get("gain", 1.0))
        a = int(float(c["t"]) * SR)
        if kind in ("rise", "bass_swell"):
            a -= int(s.shape[1] * 0.78)  # swells climax right on the cut beat
        a0 = max(0, a)
        s = s[:, a0 - a:]
        ln = max(0, min(s.shape[1], n - a0))
        if ln > 0:
            fx[:, a0:a0 + ln] += s[:, :ln]
            # Subtle sidechain dip on heavy transitions so SFX punches cleanly
            if kind in ("sub_drop", "hit", "whoosh", "air_whoosh"):
                dip_len = min(int(SR * 0.24), n - a0)
                if dip_len > 0:
                    u = np.linspace(0.0, 1.0, dip_len)
                    dip = 0.72 + 0.28 * (u ** 1.4)
                    sfx_duck[a0:a0 + dip_len] = np.minimum(sfx_duck[a0:a0 + dip_len], dip)

    for f in cfg.get("files", []):
        x = read_wav(base / f["path"]) * float(f.get("gain", 1.0))
        a = int(float(f.get("t", 0)) * SR)
        ln = max(0, min(x.shape[1], n - a))
        if ln > 0:
            ext[:, a:a + ln] += x[:, :ln]

    music *= sfx_duck

    if np.any(ext):
        mono_ext = np.mean(np.abs(ext), axis=0)
        speech = lowpass(mono_ext, 4000, passes=1) > 0.01
        music *= np.where(speech, float(cfg.get("duck", 0.35)), 1.0)

    mix = music * float(cfg.get("music_gain", 1.0)) + fx * float(cfg.get("sfx_gain", 0.90)) + ext
    mix = mid_side_tighten(mix, mono_below_hz=100.0)

    # Studio Master Bus: RMS leveling + Pedalboard glue compressor & transparent -1 dBFS limiter
    target_rms = float(cfg.get("target_rms", 0.14))
    cur_rms = float(np.sqrt(np.mean(mix ** 2)))
    if cur_rms > 1e-6:
        gain = min(4.0, target_rms / cur_rms)
        mix = mix * gain

    pb = _try_pedalboard()
    if pb is not None:
        mix = apply_pedalboard(
            mix,
            [
                pb.HighpassFilter(cutoff_frequency_hz=26.0),
                pb.Compressor(threshold_db=-12.0, ratio=2.2, attack_ms=8.0, release_ms=110.0),
                pb.Limiter(threshold_db=-1.0, release_ms=65.0),
            ],
        )
    else:
        mix = np.tanh(mix * 1.15) / np.tanh(1.15)

    peak = float(np.max(np.abs(mix))) or 1.0
    if peak > 0.891:
        mix = mix / peak * 0.891  # -1.0 dBFS ceiling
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
    n_whoosh = sum(1 for c in cfg.get("sfx", []) if c.get("type") in ("whoosh", "air_whoosh"))
    if dur and n_whoosh > max(1, dur / 2):
        errs.append("too many whooshes (max about one per cut)")
    return errs


def ps_quote(text):
    """Escape a string for a single-quoted PowerShell literal."""
    return text.replace("'", "''")


def _ps(script):
    return subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True, text=True, encoding="utf-8", errors="ignore",
    )


_PS_PRE = "Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"


def tts(text, out, voice=None, rate=0):
    """EXPERIMENTAL Windows TTS -> WAV. Robotic quality; prefer a recorded voice file."""
    if platform.system() != "Windows":
        return {"status": "error", "error": "TTS is Windows only", "experimental": True}
    out = Path(out).resolve()
    sel = f" $s.SelectVoice('{ps_quote(voice)}');" if voice else ""
    r = _ps(
        _PS_PRE + sel + f" $s.Rate = {int(rate)}; $s.SetOutputToWaveFile('{ps_quote(str(out))}');"
        f" $s.Speak('{ps_quote(text)}'); $s.Dispose()"
    )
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
    """Write mono (N,) or stereo (2, N) float64 array to 16-bit 48kHz stereo WAV."""
    st = np.stack([x, x], axis=1) if x.ndim == 1 else x.T
    st = np.clip(st, -1.0, 1.0)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())


# ---------------- reel: score + effects written from the cues block of an HTML+GSAP reel ----------------
REEL_STYLES = ("funk", "jazz", "house", "lofi", "trap")
REEL_KEY = 0.0


def reel_hz(m): return 440 * 2 ** ((m + REEL_KEY - 69) / 12)
def reel_t(d): return np.arange(int(d * SR)) / SR
def reel_env(t, a, d): return np.minimum(1, t / a) * np.exp(-t / d)


def reel_filt(x, lo=None, hi=None):
    f = np.fft.rfftfreq(len(x), 1 / SR); X = np.fft.rfft(x)
    if hi: X *= 1 / np.sqrt(1 + (f / hi) ** 6)
    if lo: X *= 1 - 1 / np.sqrt(1 + (f / lo) ** 6)
    return np.fft.irfft(X, len(x))


class ReelMix:
    def __init__(s, dur, seed):
        s.n = int(dur * SR); s.b = {}; s.rng = np.random.default_rng(seed)

    def put(s, bus, x, at, g=1.0, pan=0.0):
        b = s.b.setdefault(bus, np.zeros((s.n, 2))); i = int(at * SR)
        if i >= s.n: return
        if i < 0: x = x[-i:]; i = 0
        j = min(s.n, i + len(x)); b[i:j, 0] += x[:j - i] * g * np.sqrt((1 - pan) / 2); b[i:j, 1] += x[:j - i] * g * np.sqrt((1 + pan) / 2)

    def noise(s, d): return s.rng.standard_normal(int(d * SR))


def reel_ep(m, d, v=1.0):
    t = reel_t(d); f = reel_hz(m)
    return np.sin(2 * np.pi * f * t + 1.9 * v * np.exp(-t * 5) * np.sin(2 * np.pi * f * t) + .12 * np.exp(-t * 28) * np.sin(2 * np.pi * f * 14 * t)) * reel_env(t, .003, .7) * (1 + .1 * np.sin(2 * np.pi * 5 * t))


def reel_saw(m, d, det=9):
    t = reel_t(d); return sum(2 * ((t * reel_hz(m) * 2 ** (c / 1200) + k * .37) % 1) - 1 for k, c in enumerate((-det, -det / 3, det / 3, det))) / 4


def reel_marimba(m, d=.5):
    t = reel_t(d); f = reel_hz(m); return (np.sin(2 * np.pi * f * t) + .35 * np.sin(2 * np.pi * 3.9 * f * t) * np.exp(-t * 28)) * reel_env(t, .002, .16)


def reel_bass(m, d, drive=2.2, dec=.22):
    t = reel_t(d); f = reel_hz(m); return np.tanh(drive * (np.sin(2 * np.pi * f * t) + .45 * np.sin(4 * np.pi * f * t) * np.exp(-t * 9))) * reel_env(t, .004, dec) * np.minimum(1, (d - t) / .01)


def reel_kick(p=48, a=150, d=.2):
    t = reel_t(.45); return np.sin(2 * np.pi * (p * t + a / 38 * (1 - np.exp(-t * 38)) / 1)) * reel_env(t, .001, d)


def reel_snare(M, d=.1, tone=190):
    t = reel_t(.32); return .5 * np.sin(2 * np.pi * tone * t) * reel_env(t, .001, .05) + reel_filt(M.noise(.32), 900) * reel_env(t, .001, d) * .7


def reel_clap(M):
    x = np.zeros(int(.3 * SR)); t = reel_t(.12)
    for k in (0, .011, .022):
        i = int(k * SR); x[i:i + len(t)] += reel_filt(M.noise(.12), 700, 7000)[:len(t)] * reel_env(t, .001, .03)
    return x


def reel_hat(M, d=.02): t = reel_t(.12); return reel_filt(M.noise(.12), 6500) * reel_env(t, .0006, d)


REEL_CHORDS = {  # chords (midi), roots
    "funk": ([(60, 64, 67, 71), (57, 60, 64, 67), (62, 65, 69, 72), (55, 59, 62, 65)], (36, 33, 38, 31)),
    "jazz": ([(58, 62, 65, 69), (55, 58, 62, 65), (60, 63, 67, 70), (53, 57, 60, 63)], (34, 31, 36, 29)),
    "house": ([(57, 60, 64, 67), (53, 57, 60, 64), (60, 64, 67, 71), (55, 59, 62, 67)], (33, 29, 36, 31)),
    "lofi": ([(61, 65, 68, 72), (60, 63, 67, 70), (58, 61, 65, 68), (56, 60, 63, 67)], (37, 36, 34, 32)),
    "trap": ([(62, 65, 69), (62, 65, 70), (60, 64, 67), (61, 64, 69)], (38, 34, 36, 33)),
}


def reel_compose(M, style, bpm, cuts, dur):
    B = 60 / bpm; ch, root = REEL_CHORDS[style]; end = dur - 1.6; nb = int(dur / B) + 1; last = cuts[-1]
    lvl = lambda t: 0 if t < cuts[0] - .01 else 1 if t < cuts[1] - .01 else 3 if t >= last - .01 else 2
    for q in range(nb):
        t = q * B; c = (q // 4) % 4; p = q % 4; L = lvl(t)
        if t > end: break
        if style == "funk":
            if L >= 1 or q % 2 == 0: M.put("dr", reel_kick(), t, .8 if p in (0, 2) else 0)
            if p in (1, 3): M.put("dr", reel_clap(M), t, .5 if L else .3)
            for e in range(4): M.put("dr", reel_hat(M, .04 if e == 2 else .015), t + (e + (.12 if e % 2 else 0)) * B / 4, (.3 if e == 2 else .13) * (1 if L else .6), .3)
            for off, o, g in ((0, 0, 1), (.75, 12, .7), (1.5, 0, .8), (2.5, 7, .7), (3.25, 12, .8)):
                if int(off) == p: M.put("bs", reel_bass(root[c] + o + 12, .24, 2.8, .13), t + off % 1 * B, .5 * g)
            for off in (.5, 1.75, 3.5):
                if int(off) == p and L >= 1: [M.put("ky", reel_filt(reel_saw(m + 12, .16), 300, 3800) * reel_env(reel_t(.16), .003, .06), t + off % 1 * B, .22, (k - 1.5) / 3) for k, m in enumerate(ch[c])]
            if L >= 2: M.put("ld", reel_marimba((76, 79, 83, 79)[p] + (0, -3, 2, -5)[c] % 5, .4), t + (.5 if p % 2 else 0) * B, .24, -.3)
        elif style == "jazz":
            w = (0, 4, 7, 9)[p]; M.put("bs", reel_bass(root[c] + 12 + w, B * .95, 1.2, .3), t, .55)
            for off, g in ((0, .5), (.66, .3)): M.put("dr", reel_filt(M.noise(.2), 3500, 11000) * reel_env(reel_t(.2), .01, .05), t + off * B * (1 if p % 2 or off == 0 else 1), g * .35, .25)
            if p in (1, 3): M.put("dr", reel_snare(M, .05, 240), t, .16 + .06 * L)
            if L >= 1 and p == 0: M.put("dr", reel_kick(50, 90, .14), t, .45)
            for off in ((0, 2.66) if c % 2 else (.66, 2)):
                if int(off) == p: [M.put("ky", reel_ep(m, 1.5, .8), t + off % 1 * B + k * .008, .2, (k - 1.5) / 3.5) for k, m in enumerate(ch[c])]
            if L >= 2: M.put("ld", reel_ep((77, 74, 72, 70)[p] + (0, -2, 3, 1)[c], .8, .5), t + (.66 if p in (1, 3) else 0) * B, .2, .25)
        elif style == "house":
            if L >= 1: M.put("dr", reel_kick(47, 170, .24), t, .95); M.put("dr", reel_hat(M, .05), t + B / 2, .34, .2)
            if L >= 1 and p % 2: M.put("dr", reel_clap(M), t, .55)
            if L == 0 and p == 0: M.put("dr", reel_kick(47, 120, .2), t, .5)
            for off in (0, .75, 1.5, 2.5, 3.25):
                if int(off) == p: [M.put("ky", reel_ep(m, .7, 1.2) + .35 * reel_filt(reel_saw(m, .7), 200, 2600) * reel_env(reel_t(.7), .003, .16), t + off % 1 * B, .2, (k - 1.5) / 3) for k, m in enumerate(ch[c])]
            if L >= 1: [M.put("bs", reel_bass(root[c] + (12 if e else 24), B / 2 * .9, 2, .15), t + (.5 if e else .25) * B, .5) for e in (0, 1)]
            if L >= 2: M.put("ld", reel_marimba(ch[c][p % 4] + 24, .35), t + B / 4, .17, .35); M.put("ld", reel_marimba(ch[c][(p + 2) % 4] + 24, .35), t + 3 * B / 4, .14, -.35)
        elif style == "lofi":
            sw = .08 * B
            if L >= 1:
                if p in (0, 2): M.put("dr", reel_kick(44, 80, .2), t + (0 if p == 0 else B / 2), .8)
                if p in (1, 3): M.put("dr", reel_filt(reel_snare(M, .09), None, 4200), t, .55)
                for e in (0, 1): M.put("dr", reel_filt(reel_hat(M, .02), None, 9000), t + e * (B / 2 + sw), .2, .3)
            if p == 0: [M.put("ky", reel_ep(m, 3.0, .7), t + k * .03, .26, (k - 1.5) / 3) for k, m in enumerate(ch[c])]; M.put("bs", reel_bass(root[c] + 12, B * 2, 1, .7), t, .5 if L else .25)
            if p == 2: [M.put("ky", reel_ep(m, 1.6, .5), t + B / 2 + sw + k * .01, .16, (k - 1.5) / 3) for k, m in enumerate(ch[c][1:])]
            M.put("ld", reel_ep((80, 77, 75, 72)[p] + (0, 0, -2, -1)[c], 1.2, .4), t + (B / 2 + sw if p % 2 else 0), .13 + .02 * L, -.25)
        else:
            if p == 0 or (p == 2 and L): t8 = reel_t(1.2); M.put("bs", np.tanh(2.4 * np.sin(2 * np.pi * (reel_hz(root[c]) * t8 + 1.6 * (1 - np.exp(-t8 * 26))))) * reel_env(t8, .002, .42), t + (.5 * B if p == 2 else 0), .62)
            if p == 2: M.put("dr", reel_clap(M), t, .62); M.put("dr", reel_snare(M, .08), t, .3)
            if p == 0 or (p == 3 and L >= 2): M.put("dr", reel_kick(50, 160, .16), t, .7)
            roll = 3 if p == 3 and c % 2 else 2
            for e in range(roll): M.put("dr", reel_hat(M, .014), t + e * B / roll, .2, .25)
            M.put("ld", reel_marimba(ch[c][(q * 2) % 3] + 12 + (12 if p == 3 else 0), .5), t, .2 if L else .13, -.3)
            if L >= 1: M.put("ld", reel_marimba(ch[c][(q + 1) % 3] + 24, .4), t + B / 2, .1, .4)
            if p == 0: M.put("ky", reel_filt(sum(reel_saw(m, 4 * B, 14) for m in ch[c]), 150, 1100) * np.minimum(1, reel_t(4 * B) / .4), t, .1)
    if style in ("lofi",): M.put("fx", reel_filt(M.noise(dur), 400, 5000) * .012 + (M.rng.random(int(dur * SR)) > .99992) * .12, 0, 1)
    for k in range(3): [M.put("ky", reel_ep(m + (12 if k == 2 else 0), 2.4, .9), end + .05 + .03 * k, .15, (i - 1.5) / 3) for i, m in enumerate(ch[0])] if k != 1 else None
    M.put("bs", reel_bass(root[0] + 12, 1.6, 1.4, .7), end + .05, .5)
    for x in cuts:  # scene cut: short swell + low hit
        t = reel_t(.45); M.put("fx", reel_filt(M.noise(.45), 1500, 9000) * (t / .45) ** 3, x - .45, .2)
        t = reel_t(.7); M.put("fx", np.sin(2 * np.pi * (42 * t + 1.7 * (1 - np.exp(-t * 20)))) * reel_env(t, .002, .2), x, .5)


def reel_sfx(M, k):
    N = M.noise
    if k == "pop": t = reel_t(.16); return np.sin(2 * np.pi * (420 * t + 9 * (1 - np.exp(-t * 40)))) * reel_env(t, .001, .035)
    if k == "tick": t = reel_t(.07); return (np.sin(2 * np.pi * 2300 * t) + .6 * reel_filt(N(.07), 3000)) * reel_env(t, .0005, .009)
    if k == "key": t = reel_t(.08); return reel_filt(N(.08), 1200, 7000) * reel_env(t, .0005, .01) + .5 * np.sin(2 * np.pi * 320 * t) * reel_env(t, .001, .015)
    if k == "stamp": t = reel_t(.5); return 1.2 * np.sin(2 * np.pi * (62 * t + 2.2 * (1 - np.exp(-t * 30)))) * reel_env(t, .001, .11) + .7 * reel_filt(N(.5), 300, 4000) * reel_env(t, .0005, .025)
    if k == "block": t = reel_t(.2); return .9 * np.sin(2 * np.pi * (170 * t + 1.2 * (1 - np.exp(-t * 50)))) * reel_env(t, .001, .04) + .4 * reel_filt(N(.2), 900, 5000) * reel_env(t, .0005, .008)
    if k in ("whoosh", "swish"): d = .6 if k == "whoosh" else .3; t = reel_t(d); return reel_filt(N(d), 500, 5200 if k == "whoosh" else 8000) * np.sin(np.pi * t / d) ** 2.5
    if k == "rewind": t = reel_t(1.25); return (.5 * np.sin(2 * np.pi * (1500 * t - 480 * t * t)) * (np.sin(2 * np.pi * 26 * t) > 0) + .4 * reel_filt(N(1.25), 900, 5000)) * np.sin(np.pi * t / 1.25) ** .7 * .5
    if k == "riser": t = reel_t(1.25); return (.6 * np.sin(2 * np.pi * (220 * t + 260 * t * t)) + .7 * reel_filt(N(1.25), 1500, 9000)) * (t / 1.25) ** 2.2
    if k == "draw": t = reel_t(2); return reel_filt(N(2), 2200, 7000) * (.6 + .4 * np.sin(2 * np.pi * 5 * t)) * np.sin(np.pi * t / 2) ** .8 * .35
    if k == "chime": return sum(np.pad(reel_ep(m, 1.6, .5), (int(i * .07 * SR), 0))[:int(1.6 * SR)] for i, m in enumerate((79, 83, 86, 91))) * .5
    raise ValueError("unknown reel effect: " + k)


REEL_GAIN = {"tick": .3, "key": .4, "pop": .42, "stamp": .8, "block": .42, "whoosh": .5, "swish": .38, "rewind": .45, "riser": .42, "draw": .4, "chime": .34}


# A repeated effect must not sound like a machine gun: later takes shift by up to 1 semitone and up to 2 dB down.
REEL_TAKES = ((0, 0), (-.7, -1.5), (.5, -.6), (-.3, -2), (.9, -1), (-1, -.3), (.2, -1.8))
REEL_TONAL = ("chime", "riser", "rewind")  # carry a pitch the score relies on: level only


def reel_vary(kind, i):
    """(semitones, dB) for the i-th use of an effect; the first is the designed sound."""
    p, g = REEL_TAKES[i % len(REEL_TAKES)]
    return (0 if kind in REEL_TONAL else p), g


def reel_repitch(x, semitones):
    return x if not semitones else np.interp(np.arange(0, len(x) - 1, 2 ** (semitones / 12)), np.arange(len(x)), x)


def reel_reverb(x, sec, wet, seed):
    r = np.random.default_rng(seed); n = int(sec * SR); y = np.zeros_like(x); m = 1 << (len(x) + n).bit_length()
    for c in (0, 1):
        ir = reel_filt(r.standard_normal(n), 250, 6000) * np.exp(-np.arange(n) / SR * 6.9 / sec); ir[:int(.012 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum())
        y[:, c] = np.fft.irfft(np.fft.rfft(x[:, c], m) * np.fft.rfft(ir, m), m)[:len(x)]
    return x + wet * y


def reel_plan(html: Path):
    """The cues block and data-duration of a reel composition."""
    h = Path(html).read_text(encoding="utf-8")
    m = re.search(r'id="cues">(.*?)</script>', h, re.S)
    d = re.search(r'data-duration="([\d.]+)"', h)
    if not m or not d:
        raise ValueError(f"{Path(html).name}: needs data-duration and <script type=application/json id=cues>")
    j = json.loads(m.group(1))
    if j.get("style") not in REEL_STYLES:
        raise ValueError(f"style must be one of {', '.join(REEL_STYLES)}")
    if len(j.get("cuts") or []) < 2:
        raise ValueError("cues.cuts needs at least two scene cuts (seconds)")
    bad = sorted({k for _, k in j["cues"]} - set(REEL_GAIN))
    if bad:
        raise ValueError(f"unknown reel effect: {', '.join(bad)}")
    return j, float(d.group(1))


def reel_build(html: Path, out: Path) -> dict:
    global REEL_KEY
    j, dur = reel_plan(html)
    REEL_KEY = float(j.get("key", 0))  # semitones; gives two reels of one style their own tonality
    M = ReelMix(dur, int(j.get("seed", sum(map(ord, Path(html).stem)))))
    reel_compose(M, j["style"], j["bpm"], j["cuts"], dur)
    B = 60 / j["bpm"]; tt = np.arange(M.n) / SR
    if j["style"] in ("house", "funk"):
        d = .45 + .55 * np.minimum(1, (tt % B) / (.55 * B)); d[tt < j["cuts"][0]] = 1
        for k in ("ky", "bs"): M.b[k] *= d[:, None]
    dry = M.b.get("dr", 0) * 1.0 + M.b.get("bs", 0) + M.b.get("fx", 0); wet = M.b["ky"] + M.b.get("ld", 0)
    mus = dry + reel_reverb(wet, 1.8, .3, 5); mus /= np.sqrt((mus ** 2).mean()) / .13
    S = ReelMix(dur, 7); used = {}
    for i, (t, k) in enumerate(j["cues"]):
        semi, db = reel_vary(k, used.get(k, 0)); used[k] = used.get(k, 0) + 1
        x = reel_repitch(reel_sfx(S, k), semi); x = x / np.abs(x).max(); S.put("s", x, t, REEL_GAIN[k] * 10 ** (db / 20), .25 * np.sin(i * 2.1))
        a, b = int(t * SR), int((t + .22) * SR)  # the bed dips under the strongest effects
        if k in ("stamp", "chime"): mus[a:b] *= (.6 + .4 * np.linspace(0, 1, len(mus[a:b])) ** 2)[:, None]
    s = reel_reverb(S.b["s"], .9, .14, 9) * .55; x = np.tanh((mus + s) * 1.15)
    f = np.ones(M.n); f[-int(.7 * SR):] = np.linspace(1, 0, int(.7 * SR)) ** 1.6; f[:240] = np.linspace(0, 1, 240); x *= f[:, None]; x *= .84 / np.abs(x).max()
    out.parent.mkdir(parents=True, exist_ok=True)
    write_wav(out, x.T)
    return {"out": str(out), "style": j["style"], "bpm": j["bpm"], "seconds": round(dur, 2), "sfx": len(j["cues"]),
            "sfx_vs_music_db": round(20 * float(np.log10(np.abs(s).max() / np.abs(mus).max())), 1)}


def reel_main(argv) -> int:
    ap = argparse.ArgumentParser(prog="motion_audio.py reel", description="Original score + effects for reel compositions, from the cues block inside each HTML file.")
    ap.add_argument("html", nargs="*", type=Path)
    ap.add_argument("--out-dir", type=Path, help="default: next to the composition")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    res = {"status": "ok", "styles": list(REEL_STYLES), "effects": sorted(REEL_GAIN), "tracks": []}
    try:
        for h in a.html:
            res["tracks"].append(reel_build(h, (a.out_dir or h.parent) / f"{h.stem}.wav"))
    except Exception as e:
        res.update(status="error", error=f"{type(e).__name__}: {e}")
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res["status"] == "ok" else 1


def selftest():
    """Offline. Pure logic always; synthesis + WAV round trip only when numpy is installed."""
    import tempfile
    failures, skipped = [], []
    if validate_cues({"duration": 5, "mood": "tech", "sfx": [{"t": 0.0, "type": "sub_drop"}, {"t": 1.0, "type": "glass_tap"}, {"t": 2.0, "type": "air_whoosh"}]}):
        failures.append("valid v6 tech cues rejected")
    if not validate_cues({"duration": 5, "mood": "loud", "sfx": [{"t": 9, "type": "boom"}]}):
        failures.append("invalid cues accepted")
    if ps_quote("it's") != "it''s":
        failures.append("PowerShell quoting")
    try:
        import numpy  # noqa: F401
    except ImportError:
        skipped.append("synthesis (numpy not installed)")
    else:
        for k in SFX_TYPES:
            x = sfx(k)
            if x.shape[0] != 2 or not x.shape[1] or not np.isfinite(x).all():
                failures.append(f"{k} sfx invalid shape or non-finite")
        for k in REEL_GAIN:
            if not np.isfinite(reel_sfx(ReelMix(1, 1), k)).all():
                failures.append(f"reel effect {k} non-finite")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "selftest.wav"
            x = sfx("warm_confirm")
            write_wav(out, x)
            rt = read_wav(out)
            if rt.shape != x.shape:
                failures.append(f"WAV round trip shape mismatch {rt.shape} != {x.shape}")
    return {
        "status": "ok" if not failures else "fail",
        "selftest": "motion_audio.py",
        "dsp_scipy": _try_scipy() is not None,
        "dsp_pedalboard": _try_pedalboard() is not None,
        "sfx_count": len(SFX_TYPES),
        "failures": failures,
        "skipped": skipped,
    }


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "reel":
        sys.exit(reel_main(sys.argv[2:]))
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
        res = {
            "status": "ok",
            "sfx": list(SFX_TYPES),
            "moods": list(MOODS),
            "sample_rate": SR,
            "dsp_scipy": _try_scipy() is not None,
            "dsp_pedalboard": _try_pedalboard() is not None,
        }
    else:
        try:
            p = Path(a.cues).resolve()
            cfg = read_data(p)
            bad = validate_cues(cfg)
            if bad:
                raise ValueError("; ".join(bad))
            x = build(cfg, p.parent)
            out = Path(a.out) if Path(a.out).is_absolute() else p.parent / a.out
            write_wav(out, x)
            rms = float(np.sqrt(np.mean(x ** 2)))
            peak_db = round(20 * float(np.log10(max(float(np.max(np.abs(x))), 1e-9))), 2)
            res = {
                "status": "ok",
                "out": str(out),
                "sample_rate": SR,
                "channels": 2,
                "seconds": round(x.shape[1] / SR, 2),
                "sfx": len(cfg.get("sfx", [])),
                "dsp_scipy": _try_scipy() is not None,
                "dsp_pedalboard": _try_pedalboard() is not None,
                "rms": round(rms, 4),
                "peak_dbfs": peak_db,
            }
        except Exception as e:
            res = {"status": "error", "error": f"{type(e).__name__}: {e}"}
    print(json.dumps(res, ensure_ascii=False))
    sys.exit(0 if res["status"] == "ok" else 1)


if __name__ == "__main__":
    main()
