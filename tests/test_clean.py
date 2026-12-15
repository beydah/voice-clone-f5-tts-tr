"""Unit tests for reference audio acoustic analysis and 24 kHz studio cleaning."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from voice_clone.clean import analyze_reference_audio, clean_reference_audio


def _write_tone_wav(
    path: Path,
    *,
    duration_sec: float,
    sr: int = 24000,
    amplitude: float = 0.2,
    channels: int = 1,
    lead_silence_sec: float = 0.0,
    tail_silence_sec: float = 0.0,
    speech_pauses: bool = False,
    noise_std: float = 0.0,
) -> Path:
    t = np.linspace(0, duration_sec, int(sr * duration_sec), endpoint=False)
    envelope = 0.6 + 0.4 * np.sin(2 * np.pi * 3.0 * t)
    if speech_pauses:
        # Realistic brief breath/word gaps every 1.2s
        gate = ((t % 1.2) < 0.95).astype(np.float64)
        envelope = envelope * gate
    sig = amplitude * envelope * np.sin(2 * np.pi * 220.0 * t)
    if noise_std > 0:
        rng = np.random.default_rng(42)
        sig = sig + rng.normal(0.0, noise_std, size=len(sig))
    lead = np.zeros(int(sr * lead_silence_sec))
    tail = np.zeros(int(sr * tail_silence_sec))
    mono = np.concatenate([lead, sig, tail]).astype(np.float32)
    if channels > 1:
        data = np.column_stack([mono for _ in range(channels)])
    else:
        data = mono
    sf.write(str(path), data, sr, subtype="PCM_16")
    return path


def test_analyze_optimal_reference_audio(tmp_path: Path) -> None:
    wav = _write_tone_wav(
        tmp_path / "good.wav",
        duration_sec=8.0,
        sr=24000,
        amplitude=0.22,
        speech_pauses=True,
    )
    report = analyze_reference_audio(wav)
    assert report.status == "optimal"
    assert report.sample_rate == 24000
    assert report.channels == 1
    assert 7.9 <= report.duration_sec <= 8.1
    assert report.estimated_snr_db >= 20.0
    assert report.issues == []


def test_analyze_flags_short_silent_noisy_and_clipping_clips(tmp_path: Path) -> None:
    silent = tmp_path / "silent.wav"
    sf.write(str(silent), np.zeros(24000 * 3, dtype=np.float32), 24000)
    silent_report = analyze_reference_audio(silent)
    assert silent_report.status == "error"

    noisy = _write_tone_wav(
        tmp_path / "noisy.wav",
        duration_sec=7.0,
        amplitude=0.18,
        speech_pauses=True,
        noise_std=0.06,
    )
    noisy_report = analyze_reference_audio(noisy)
    assert noisy_report.status == "warning"
    assert any("signal-to-noise" in issue.lower() for issue in noisy_report.issues)

    clipped = _write_tone_wav(tmp_path / "clipped.wav", duration_sec=6.0, amplitude=1.2)
    clipped_report = analyze_reference_audio(clipped)
    assert clipped_report.status == "warning"
    assert any("clipping" in issue.lower() for issue in clipped_report.issues)


def test_clean_reference_audio_creates_parent_resamples_trims_and_normalizes(tmp_path: Path) -> None:
    raw = _write_tone_wav(
        tmp_path / "raw_stereo.wav",
        duration_sec=6.0,
        sr=48000,
        amplitude=0.05,
        channels=2,
        lead_silence_sec=1.2,
        tail_silence_sec=1.2,
    )
    out = tmp_path / "nested" / "dir" / "cleaned.wav"
    saved = clean_reference_audio(raw, out, target_sr=24000)

    assert saved == out
    assert out.is_file()
    # Ensure no leftover temp_* files
    assert list(out.parent.glob("temp_*")) == []

    data, sr = sf.read(str(out))
    assert sr == 24000
    assert data.ndim == 1
    # Trimmed away leading & trailing silence (~8.4s -> ~6.2s)
    assert 5.5 <= len(data) / sr <= 7.0
    # Respects -1.0 dBFS peak ceiling
    assert float(np.max(np.abs(data))) <= 0.90


def test_clean_reference_audio_handles_ultra_short_clip_without_crash(tmp_path: Path) -> None:
    tiny = _write_tone_wav(tmp_path / "tiny.wav", duration_sec=0.015, sr=24000, amplitude=0.2)
    out = tmp_path / "tiny_clean.wav"
    saved = clean_reference_audio(tiny, out, target_sr=24000)
    assert saved.is_file()


def test_clean_reference_audio_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        clean_reference_audio(tmp_path / "missing.wav", tmp_path / "out.wav")
