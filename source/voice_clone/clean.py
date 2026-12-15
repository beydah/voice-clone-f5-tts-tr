"""Audio quality analysis, cleaning, and normalization for Turkish F5-TTS reference voices.

Key defaults tuned for F5-TTS Flow Matching:
- 24,000 Hz mono PCM-16 WAV (matches Vocos native sample rate; configurable via target_sr).
- DC offset removal + 75 Hz 4th-order Butterworth high-pass filter.
- Safe adaptive energy VAD silence trimming (handles silent or ultra-short clips cleanly).
- Broadcast RMS loudness targeting (-16 dBFS) + true-peak ceiling limiter (-1.0 dBFS).
- Smooth head/tail linear micro-fades to eliminate digital clicks.
"""

from __future__ import annotations

import math
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

OPTIMAL_MIN_DURATION_SEC = 5.0
OPTIMAL_MAX_DURATION_SEC = 12.0
HARD_MAX_DURATION_SEC = 20.0
CLIPPING_THRESHOLD = 0.99
MAX_SAFE_CLIPPING_RATIO = 0.001  # 0.1%


@dataclass(frozen=True)
class AudioQualityReport:
    """Structured pre-flight acoustic diagnostic for a reference voice recording."""

    path: str
    duration_sec: float
    sample_rate: int
    channels: int
    rms_dbfs: float
    peak_dbfs: float
    clipping_ratio: float
    estimated_snr_db: float
    status: str  # "optimal" | "warning" | "error"
    issues: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "duration_sec": round(self.duration_sec, 3),
            "sample_rate": self.sample_rate,
            "channels": self.channels,
            "rms_dbfs": round(self.rms_dbfs, 2),
            "peak_dbfs": round(self.peak_dbfs, 2),
            "clipping_ratio": round(self.clipping_ratio, 6),
            "estimated_snr_db": round(self.estimated_snr_db, 2),
            "status": self.status,
            "issues": list(self.issues),
            "recommendations": list(self.recommendations),
        }


def _read_audio_mono(input_path: Path) -> tuple[np.ndarray, int, int]:
    """Reads an audio file into float64 mono samples, returning (samples, sr, orig_channels)."""
    import soundfile as sf

    try:
        data, sr = sf.read(str(input_path), dtype="float64", always_2d=True)
        orig_channels = int(data.shape[1])
        mono = data.mean(axis=1)
        return mono, int(sr), orig_channels
    except Exception:
        # Fallback for container formats soundfile/libsndfile cannot decode (e.g. M4A/MP4/AAC)
        from pydub import AudioSegment

        seg = AudioSegment.from_file(str(input_path))
        orig_channels = int(seg.channels)
        sr = int(seg.frame_rate)
        with tempfile.TemporaryDirectory(prefix="voice_clone_") as tmp_dir:
            tmp_wav = Path(tmp_dir) / "decoded.wav"
            seg.set_channels(1).export(str(tmp_wav), format="wav")
            data, sr = sf.read(str(tmp_wav), dtype="float64", always_2d=False)
        return np.asarray(data, dtype=np.float64), int(sr), orig_channels


def _to_dbfs(linear: float) -> float:
    if linear <= 1e-12:
        return -120.0
    return 20.0 * math.log10(linear)


def _estimate_snr_db(samples: np.ndarray, sr: int) -> float:
    """Estimates speech-to-noise ratio (dB) comparing active upper energy frames to noise floor."""
    frame_len = max(1, int(sr * 0.02))
    if len(samples) < frame_len * 3:
        return 0.0

    num_frames = len(samples) // frame_len
    framed = samples[: num_frames * frame_len].reshape(num_frames, frame_len)
    frame_rms = np.sqrt(np.mean(framed**2, axis=1))
    speech_rms = float(np.percentile(frame_rms, 85))
    noise_rms = float(np.percentile(frame_rms, 5))

    if speech_rms <= 1e-12:
        return 0.0
    if noise_rms <= 1e-12:
        return 60.0
    return max(0.0, min(60.0, 20.0 * math.log10(speech_rms / noise_rms)))


def analyze_reference_audio(input_path: str | Path) -> AudioQualityReport:
    """Inspects a reference audio clip against F5-TTS zero-shot acoustic guidelines."""
    path = Path(input_path)
    if not path.is_file():
        raise FileNotFoundError(f"Input audio not found: {path}")

    samples, sr, channels = _read_audio_mono(path)
    duration_sec = len(samples) / sr if sr > 0 else 0.0
    peak = float(np.max(np.abs(samples))) if len(samples) else 0.0
    rms = float(np.sqrt(np.mean(samples**2))) if len(samples) else 0.0
    clipping_ratio = float(np.mean(np.abs(samples) >= CLIPPING_THRESHOLD)) if len(samples) else 0.0

    rms_dbfs = _to_dbfs(rms)
    peak_dbfs = _to_dbfs(peak)
    snr_db = _estimate_snr_db(samples, sr)

    issues: list[str] = []
    recommendations: list[str] = []
    has_error = False

    if duration_sec < 1.0 or peak <= 1e-6:
        has_error = True
        issues.append("Audio is silent or shorter than 1 second.")
        recommendations.append("Record an 8-12 second speech sample reading the 29-letter pangram.")
    elif duration_sec < OPTIMAL_MIN_DURATION_SEC:
        issues.append(f"Short reference duration ({duration_sec:.1f}s < 5.0s recommended).")
        recommendations.append("Aim for 5-12 seconds so F5-TTS captures full vocal timbre.")
    elif duration_sec > HARD_MAX_DURATION_SEC:
        has_error = True
        issues.append(f"Reference audio too long ({duration_sec:.1f}s > 20.0s).")
        recommendations.append("Trim to a clean 8-12 second sentence to avoid context truncation.")
    elif duration_sec > OPTIMAL_MAX_DURATION_SEC:
        issues.append(f"Reference audio slightly long ({duration_sec:.1f}s > 12.0s sweet spot).")
        recommendations.append("8-12 seconds gives the best F5-TTS zero-shot stability.")

    if sr < 16000:
        issues.append(f"Low sample rate ({sr} Hz < 16,000 Hz).")
        recommendations.append("Record at 24 kHz or 48 kHz for crisp vocal harmonics.")

    if channels > 1:
        issues.append(f"Multi-channel audio detected ({channels} channels).")
        recommendations.append("Run `voice-clone-tr clean` to convert cleanly to mono 24 kHz WAV.")

    if clipping_ratio > MAX_SAFE_CLIPPING_RATIO:
        issues.append(f"Digital clipping detected ({clipping_ratio * 100:.2f}% of samples).")
        recommendations.append("Lower microphone gain or step back 15-20 cm off-axis.")

    if peak > 1e-6 and rms_dbfs < -32.0:
        issues.append(f"Recording level is very quiet (RMS {rms_dbfs:.1f} dBFS).")
        recommendations.append("Run `voice-clone-tr clean` to normalize loudness to -16 dBFS.")

    if peak > 1e-6 and duration_sec >= 2.0 and snr_db < 12.0:
        issues.append(f"Low estimated signal-to-noise ratio ({snr_db:.1f} dB).")
        recommendations.append("Record in a quieter room away from fans/AC hum.")

    status = "error" if has_error else ("warning" if issues else "optimal")

    return AudioQualityReport(
        path=str(path),
        duration_sec=duration_sec,
        sample_rate=sr,
        channels=channels,
        rms_dbfs=rms_dbfs,
        peak_dbfs=peak_dbfs,
        clipping_ratio=clipping_ratio,
        estimated_snr_db=snr_db,
        status=status,
        issues=issues,
        recommendations=recommendations,
    )


def _resample_audio(samples: np.ndarray, orig_sr: int, target_sr: int) -> np.ndarray:
    if orig_sr == target_sr or len(samples) == 0:
        return samples
    from scipy import signal

    gcd = math.gcd(orig_sr, target_sr)
    up = target_sr // gcd
    down = orig_sr // gcd
    return np.asarray(signal.resample_poly(samples, up, down), dtype=np.float64)


def clean_reference_audio(
    input_path: str | Path,
    output_path: str | Path = "clean_reference.wav",
    target_sr: int = 24000,
    hp_cutoff: float = 75.0,
    target_rms_dbfs: float = -16.0,
    peak_target: float = 0.89,  # ~ -1.0 dBFS ceiling
    trim_silence: bool = True,
) -> Path:
    """Preprocesses a reference voice recording into broadcast-ready mono WAV."""
    from scipy import signal
    import soundfile as sf

    in_path = Path(input_path)
    out_path = Path(output_path)

    if not in_path.is_file():
        raise FileNotFoundError(f"Input audio not found: {in_path}")
    if target_sr < 8000:
        raise ValueError(f"target_sr must be >= 8000 Hz, got {target_sr}")

    # 1. Decode to float64 mono and resample to target_sr
    samples, orig_sr, _ = _read_audio_mono(in_path)
    data = _resample_audio(samples, orig_sr, target_sr)
    sr = target_sr

    if len(data) == 0:
        raise ValueError(f"Input audio contains zero samples: {in_path}")

    # 2. Remove DC offset
    data = data - float(np.mean(data))

    # 3. 4th-order Butterworth high-pass filter (safe cutoff below Nyquist)
    nyquist = sr * 0.5
    if 0.0 < hp_cutoff < nyquist * 0.8 and len(data) > 16:
        sos = signal.butter(4, hp_cutoff, btype="highpass", fs=sr, output="sos")
        filtered = signal.sosfilt(sos, data)
    else:
        filtered = data

    # 4. Safe adaptive energy VAD trimming
    trimmed = filtered
    frame_len = max(1, int(sr * 0.02))
    hop = max(1, int(sr * 0.01))
    if trim_silence and len(filtered) >= frame_len * 3:
        starts = range(0, len(filtered) - frame_len + 1, hop)
        energies = np.array([float(np.mean(filtered[i : i + frame_len] ** 2)) for i in starts])
        if len(energies) > 0 and float(np.max(energies)) > 1e-10:
            # Adaptive threshold: 8% of 75th-percentile speech energy, floored by noise percentile
            speech_ref = float(np.percentile(energies, 75))
            noise_floor = float(np.percentile(energies, 20))
            threshold = max(speech_ref * 0.06, noise_floor * 2.0, 1e-9)
            voiced_idx = np.where(energies > threshold)[0]
            if len(voiced_idx) > 0:
                start_sample = max(0, int(voiced_idx[0]) * hop - int(sr * 0.06))
                end_sample = min(len(filtered), int(voiced_idx[-1]) * hop + frame_len + int(sr * 0.10))
                trimmed = filtered[start_sample:end_sample]

    # 5. RMS loudness normalization with true-peak ceiling limiter
    rms = float(np.sqrt(np.mean(trimmed**2))) if len(trimmed) else 0.0
    peak = float(np.max(np.abs(trimmed))) if len(trimmed) else 0.0
    if rms > 1e-9 and peak > 1e-9:
        desired_rms = 10.0 ** (target_rms_dbfs / 20.0)
        gain = desired_rms / rms
        # Cap gain so output never exceeds peak_target (-1.0 dBFS)
        max_safe_gain = peak_target / peak
        normed = trimmed * min(gain, max_safe_gain)
    elif peak > 0:
        normed = (trimmed / peak) * peak_target
    else:
        normed = trimmed.copy()

    # 6. Smooth linear edge micro-fades (15 ms in, 25 ms out)
    fade_in = int(sr * 0.015)
    fade_out = int(sr * 0.025)
    if len(normed) > fade_in + fade_out:
        if fade_in > 0:
            normed[:fade_in] *= np.linspace(0.0, 1.0, fade_in)
        if fade_out > 0:
            normed[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_path), normed.astype(np.float32), sr, subtype="PCM_16")
    return out_path
