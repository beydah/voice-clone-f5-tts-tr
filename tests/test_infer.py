"""Unit tests for checkpoint registry, stitching, audio export, and mocked synthesis."""

from __future__ import annotations

import json
import sys
import types
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest
import soundfile as sf

from voice_clone.infer import (
    DEFAULT_CHECKPOINT,
    export_audio,
    get_hf_token,
    list_checkpoints,
    resolve_checkpoint,
    stitch_audio_chunks,
    synthesize_batch,
    synthesize_text,
)


class _DummyF5Model:
    def __init__(self, sr: int = 24000) -> None:
        self.sr = sr
        self.calls: list[dict[str, object]] = []

    def infer(self, **kwargs: object) -> tuple[np.ndarray, int, None]:
        self.calls.append(kwargs)
        wav = np.full(int(self.sr * 0.4), 0.25, dtype=np.float32)
        return wav, self.sr, None


def _inject_fake_torch(monkeypatch: pytest.MonkeyPatch) -> None:
    class _Ctx:
        def __enter__(self) -> None:
            return None

        def __exit__(self, *args: object) -> None:
            return None

    fake_torch = types.SimpleNamespace(inference_mode=lambda: _Ctx())
    monkeypatch.setitem(sys.modules, "torch", fake_torch)


def test_checkpoint_registry_has_safe_default() -> None:
    presets = list_checkpoints()
    assert len(presets) >= 3
    default = resolve_checkpoint(DEFAULT_CHECKPOINT)
    assert default.format == "safetensors"
    with pytest.raises(ValueError, match="Unknown checkpoint preset"):
        resolve_checkpoint("nonexistent-model")


def test_get_hf_token_reads_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HF_TOKEN", "  hf_test_token_123  ")
    assert get_hf_token() == "hf_test_token_123"


def test_stitch_audio_chunks_uses_actual_sample_rate_and_fades() -> None:
    sr = 48000
    c1 = np.ones(sr // 2, dtype=np.float32)
    c2 = np.ones(sr // 2, dtype=np.float32)
    stitched = stitch_audio_chunks([c1, c2], sample_rate=sr, breath_pause_sec=0.25, fade_ms=10.0)
    # 0.5s + 0.25s + 0.5s = 1.25s at 48 kHz = 60,000 samples
    assert len(stitched) == int(sr * 1.25)
    # Anti-click fade starts near 0 and ends near 0
    assert abs(float(stitched[0])) < 0.01
    assert abs(float(stitched[-1])) < 0.01


def test_export_audio_falls_back_to_wav_when_ffmpeg_missing(tmp_path: Path) -> None:
    waveform = np.zeros(2400, dtype=np.float32)
    with patch("voice_clone.infer.subprocess.run", side_effect=OSError("ffmpeg missing")):
        saved = export_audio(waveform, 24000, tmp_path / "clip.mp3")
    assert saved.suffix == ".wav"
    assert saved.is_file()


def test_synthesize_text_and_batch_with_mock_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _inject_fake_torch(monkeypatch)
    ref = tmp_path / "ref.wav"
    sf.write(str(ref), np.zeros(24000, dtype=np.float32), 24000)

    model = _DummyF5Model(sr=24000)
    out = tmp_path / "out.wav"
    res = synthesize_text(
        model=model,
        ref_audio=ref,
        ref_text="Referans metin.",
        target_text="1. cümle %18 indirimli. 2. cümle API'yi test eder.",
        output_path=out,
        speed=1.05,
        cfg=2.0,
        nfe_step=24,
        seed=7,
    )
    assert res.output_path == out
    assert out.is_file()
    assert res.chunk_count == 2
    assert len(model.calls) == 2
    assert "yüzde on sekiz" in str(model.calls[0]["gen_text"])
    assert "Eypiyay'yi" in str(model.calls[1]["gen_text"])

    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            [
                {"slug": "sample-one", "text": "Merhaba dünya."},
                {"slug": "empty-item", "text": ""},
            ]
        ),
        encoding="utf-8",
    )
    batch_results = synthesize_batch(
        model=model,
        ref_audio=ref,
        ref_text="Referans metin.",
        manifest_path=manifest,
        output_dir=tmp_path / "batch_out",
    )
    assert batch_results[0]["status"] == "ok"
    assert Path(batch_results[0]["output_path"]).is_file()
    assert batch_results[1]["status"] == "skipped"


def test_synthesize_text_validates_bounds(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _inject_fake_torch(monkeypatch)
    ref = tmp_path / "ref.wav"
    sf.write(str(ref), np.zeros(24000, dtype=np.float32), 24000)
    model = _DummyF5Model()

    with pytest.raises(ValueError, match="speed"):
        synthesize_text(model, ref, "ref", "Merhaba", tmp_path / "a.wav", speed=3.5)
    with pytest.raises(ValueError, match="cfg"):
        synthesize_text(model, ref, "ref", "Merhaba", tmp_path / "a.wav", cfg=9.0)
    with pytest.raises(ValueError, match="nfe_step"):
        synthesize_text(model, ref, "ref", "Merhaba", tmp_path / "a.wav", nfe_step=2)
