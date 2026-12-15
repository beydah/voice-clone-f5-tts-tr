"""Inference, checkpoint registry, stitching, export, and batch runner for F5-TTS Turkish."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from .phonetics import split_sentences


@dataclass(frozen=True)
class CheckpointPreset:
    """Metadata for a community Turkish F5-TTS checkpoint on Hugging Face."""

    key: str
    repo_id: str
    ckpt_filename: str
    vocab_filename: str
    model_arch: str
    format: str  # "safetensors" | "pt"
    description: str

    def to_dict(self) -> dict[str, str]:
        return {
            "key": self.key,
            "repo_id": self.repo_id,
            "ckpt_filename": self.ckpt_filename,
            "vocab_filename": self.vocab_filename,
            "model_arch": self.model_arch,
            "format": self.format,
            "description": self.description,
        }


CHECKPOINT_PRESETS: dict[str, CheckpointPreset] = {
    "marduk-tr": CheckpointPreset(
        key="marduk-tr",
        repo_id="marduk-ra/F5-TTS-Turkish",
        ckpt_filename="f5_tts_turkish_1000000.safetensors",
        vocab_filename="vocab.txt",
        model_arch="F5TTS_Base",
        format="safetensors",
        description="Default 1M-step Turkish F5-TTS Base checkpoint (safe safetensors format).",
    ),
    "karayakar-tr": CheckpointPreset(
        key="karayakar-tr",
        repo_id="Karayakar/F5-TTS-Turkish",
        ckpt_filename="model_1200000.safetensors",
        vocab_filename="vocab.txt",
        model_arch="F5TTS_Base",
        format="safetensors",
        description="Community Turkish checkpoint trained on Common Voice Turkish (safetensors).",
    ),
    "openbible-tr": CheckpointPreset(
        key="openbible-tr",
        repo_id="multilingual-tts/F5-TTS-OpenBible-Turkish",
        ckpt_filename="model_last.pt",
        vocab_filename="vocab.txt",
        model_arch="F5TTS_v1_Base",
        format="pt",
        description="OpenBible Turkish 24 kHz checkpoint (PyTorch .pt; verify source trust).",
    ),
}

DEFAULT_CHECKPOINT = "marduk-tr"


@dataclass(frozen=True)
class SynthesisResult:
    """Structured telemetry returned after synthesizing speech."""

    output_path: Path
    duration_sec: float
    elapsed_sec: float
    rtf: float
    chunk_count: int
    sample_rate: int


def list_checkpoints() -> list[CheckpointPreset]:
    """Returns all registered Turkish F5-TTS checkpoint presets."""
    return list(CHECKPOINT_PRESETS.values())


def resolve_checkpoint(name: str) -> CheckpointPreset:
    """Resolves a preset key to its CheckpointPreset or raises ValueError."""
    preset = CHECKPOINT_PRESETS.get(name)
    if preset is None:
        available = ", ".join(CHECKPOINT_PRESETS.keys())
        raise ValueError(f"Unknown checkpoint preset '{name}'. Available: {available}")
    return preset


def get_hf_token() -> str | None:
    """Retrieves Hugging Face token from environment variables or optional local .env file."""
    token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_TOKEN")
    if token:
        return token.strip()
    env_file = Path(".env")
    if env_file.is_file():
        try:
            for line in env_file.read_text(encoding="utf-8").splitlines():
                stripped = line.strip()
                if stripped.startswith("#") or "=" not in stripped:
                    continue
                if stripped.startswith("HF_TOKEN=") or stripped.startswith("HUGGINGFACE_TOKEN="):
                    value = stripped.split("=", 1)[1].strip().strip('"').strip("'")
                    return value or None
        except OSError:
            pass
    return None


def resolve_device(requested: str = "auto") -> str:
    """Selects the best available PyTorch compute device."""
    if requested != "auto":
        return requested
    import torch

    if torch.cuda.is_available():
        return "cuda"
    mps = getattr(torch.backends, "mps", None)
    if mps is not None and mps.is_available():
        return "mps"
    return "cpu"


def load_model(
    device: str = "auto",
    checkpoint: str = DEFAULT_CHECKPOINT,
    ckpt_file: str | Path | None = None,
    vocab_file: str | Path | None = None,
    model_arch: str | None = None,
) -> tuple[Any, str]:
    """Loads F5-TTS Turkish weights from a Hugging Face preset or custom local files."""
    from f5_tts.api import F5TTS
    from huggingface_hub import hf_hub_download

    dev = resolve_device(device)

    if ckpt_file is not None:
        ckpt_path = str(Path(ckpt_file))
        if not Path(ckpt_path).is_file():
            raise FileNotFoundError(f"Custom checkpoint file not found: {ckpt_path}")
        if vocab_file is None:
            raise ValueError("--vocab-file is required when supplying a custom --ckpt-file.")
        vocab_path = str(Path(vocab_file))
        if not Path(vocab_path).is_file():
            raise FileNotFoundError(f"Custom vocab file not found: {vocab_path}")
        arch = model_arch or "F5TTS_Base"
        print(f"Loading custom F5-TTS checkpoint ({arch}) on [{dev.upper()}]...")
    else:
        preset = resolve_checkpoint(checkpoint)
        token = get_hf_token()
        print(
            f"Loading preset '{preset.key}' ({preset.repo_id}) on [{dev.upper()}]..."
        )
        ckpt_path = hf_hub_download(
            repo_id=preset.repo_id,
            filename=preset.ckpt_filename,
            token=token,
        )
        vocab_path = hf_hub_download(
            repo_id=preset.repo_id,
            filename=preset.vocab_filename,
            token=token,
        )
        arch = model_arch or preset.model_arch

    model = F5TTS(
        model=arch,
        ckpt_file=ckpt_path,
        vocab_file=vocab_path,
        device=dev,
    )
    print("Model initialized successfully.")
    return model, dev


def stitch_audio_chunks(
    chunks: list[np.ndarray],
    sample_rate: int,
    breath_pause_sec: float = 0.25,
    fade_ms: float = 10.0,
) -> np.ndarray:
    """Stitches synthesized sentence chunks with anti-click fades and calibrated breath pauses."""
    if not chunks:
        return np.zeros(0, dtype=np.float32)

    fade_samples = int(sample_rate * max(0.0, fade_ms) / 1000.0)
    pause_samples = int(sample_rate * max(0.0, breath_pause_sec))
    pause_chunk = np.zeros(pause_samples, dtype=np.float32)

    stitched: list[np.ndarray] = []
    for idx, raw in enumerate(chunks):
        arr = np.asarray(raw, dtype=np.float32).copy()
        if arr.ndim > 1:
            arr = arr.mean(axis=1)
        if fade_samples > 0 and len(arr) > 2 * fade_samples:
            arr[:fade_samples] *= np.linspace(0.0, 1.0, fade_samples, dtype=np.float32)
            arr[-fade_samples:] *= np.linspace(1.0, 0.0, fade_samples, dtype=np.float32)
        stitched.append(arr)
        if idx < len(chunks) - 1 and pause_samples > 0:
            stitched.append(pause_chunk)

    return np.concatenate(stitched)


def export_audio(
    waveform: np.ndarray,
    sample_rate: int,
    output_path: str | Path,
) -> Path:
    """Writes waveform to WAV, or transcodes to MP3/WebM/Opus/OGG via ffmpeg with safe fallback."""
    import soundfile as sf

    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ext = out_path.suffix.lower()

    if ext in ("", ".wav"):
        final_wav = out_path if ext == ".wav" else out_path.with_suffix(".wav")
        sf.write(str(final_wav), waveform, sample_rate, subtype="PCM_16")
        return final_wav

    codec_args: dict[str, list[str]] = {
        ".webm": ["-c:a", "libopus", "-b:a", "48k", "-vbr", "on"],
        ".opus": ["-c:a", "libopus", "-b:a", "48k", "-vbr", "on"],
        ".ogg": ["-c:a", "libopus", "-b:a", "48k", "-vbr", "on"],
        ".mp3": ["-c:a", "libmp3lame", "-b:a", "128k"],
    }
    if ext not in codec_args:
        fallback = out_path.with_suffix(".wav")
        sf.write(str(fallback), waveform, sample_rate, subtype="PCM_16")
        return fallback

    with tempfile.TemporaryDirectory(prefix="voice_clone_export_") as tmp_dir:
        tmp_wav = Path(tmp_dir) / "rendered.wav"
        sf.write(str(tmp_wav), waveform, sample_rate, subtype="PCM_16")
        cmd = ["ffmpeg", "-y", "-i", str(tmp_wav), *codec_args[ext], str(out_path)]
        try:
            subprocess.run(
                cmd,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return out_path
        except (OSError, subprocess.SubprocessError):
            fallback = out_path.with_suffix(".wav")
            sf.write(str(fallback), waveform, sample_rate, subtype="PCM_16")
            print(f"ffmpeg unavailable or failed; saved WAV fallback: {fallback}")
            return fallback


def synthesize_text(
    model: Any,
    ref_audio: str | Path,
    ref_text: str,
    target_text: str,
    output_path: str | Path,
    *,
    speed: float = 1.0,
    cfg: float = 2.2,
    nfe_step: int = 32,
    seed: int = 42,
    breath_pause_sec: float = 0.25,
    max_chars: int = 220,
    normalize: bool = True,
) -> SynthesisResult:
    """Synthesizes Turkish text in prosody-bounded chunks and exports the final speech file."""
    import torch

    ref_path = Path(ref_audio)
    out_path = Path(output_path)

    if not ref_path.is_file():
        raise FileNotFoundError(f"Reference audio missing: {ref_path}")
    if not (0.5 <= speed <= 2.0):
        raise ValueError(f"speed must be between 0.5 and 2.0, got {speed}")
    if not (0.5 <= cfg <= 5.0):
        raise ValueError(f"cfg must be between 0.5 and 5.0, got {cfg}")
    if nfe_step < 8 or nfe_step > 128:
        raise ValueError(f"nfe_step must be between 8 and 128, got {nfe_step}")

    chunks = split_sentences(target_text, max_chars=max_chars, normalize=normalize)
    if not chunks:
        raise ValueError("Target text is empty after normalization.")

    print(f"Synthesizing {len(chunks)} chunk(s)...")
    t0 = time.time()
    audio_chunks: list[np.ndarray] = []
    sr_val = 24000

    with torch.inference_mode():
        for idx, sentence in enumerate(chunks, start=1):
            s_t0 = time.time()
            infer_kwargs: dict[str, Any] = {
                "ref_file": str(ref_path),
                "ref_text": ref_text,
                "gen_text": sentence,
                "speed": speed,
                "cfg_strength": cfg,
                "nfe_step": nfe_step,
                "seed": seed,
            }
            try:
                wav, sr, _ = model.infer(**infer_kwargs)
            except TypeError:
                # Backward compatibility for mock or simplified infer signatures
                wav, sr, _ = model.infer(
                    ref_file=str(ref_path),
                    ref_text=ref_text,
                    gen_text=sentence,
                    speed=speed,
                    cfg_strength=cfg,
                )
            sr_val = int(sr)
            audio_chunks.append(np.asarray(wav, dtype=np.float32))
            s_dur = time.time() - s_t0
            print(f"  [{idx}/{len(chunks)}] {s_dur:.1f}s -> {sentence[:60]}...")

    final_audio = stitch_audio_chunks(
        audio_chunks,
        sample_rate=sr_val,
        breath_pause_sec=breath_pause_sec,
    )
    saved_path = export_audio(final_audio, sr_val, out_path)

    elapsed = time.time() - t0
    duration = len(final_audio) / sr_val if sr_val > 0 else 0.0
    rtf = elapsed / duration if duration > 0 else 0.0
    print(f"Done! Saved to: {saved_path}")
    print(f"  Duration: {duration:.1f}s | Elapsed: {elapsed:.1f}s | RTF: {rtf:.2f}")

    return SynthesisResult(
        output_path=saved_path,
        duration_sec=duration,
        elapsed_sec=elapsed,
        rtf=rtf,
        chunk_count=len(chunks),
        sample_rate=sr_val,
    )


def synthesize_batch(
    model: Any,
    ref_audio: str | Path,
    ref_text: str,
    manifest_path: str | Path,
    output_dir: str | Path,
    *,
    audio_format: str = "wav",
    speed: float = 1.0,
    cfg: float = 2.2,
    nfe_step: int = 32,
    seed: int = 42,
    max_chars: int = 220,
    normalize: bool = True,
) -> list[dict[str, Any]]:
    """Synthesizes all entries in a JSON batch manifest ({slug, text}) into output_dir."""
    manifest_file = Path(manifest_path)
    if not manifest_file.is_file():
        raise FileNotFoundError(f"Batch manifest not found: {manifest_file}")

    raw_items = json.loads(manifest_file.read_text(encoding="utf-8"))
    if not isinstance(raw_items, list):
        raise ValueError("Batch manifest must be a JSON array of objects.")

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ext = audio_format.lstrip(".").lower()

    results: list[dict[str, Any]] = []
    for index, entry in enumerate(raw_items, start=1):
        if not isinstance(entry, dict):
            results.append({"index": index, "status": "error", "error": "Entry must be a JSON object"})
            continue

        slug = str(entry.get("slug") or f"item_{index:03d}").strip()
        safe_slug = "".join(c if c.isalnum() or c in "-_" else "_" for c in slug) or f"item_{index:03d}"
        text = str(entry.get("text") or entry.get("narration_text") or "").strip()
        if not text:
            results.append({"index": index, "slug": safe_slug, "status": "skipped", "error": "Empty text"})
            continue

        target_file = out_dir / f"{safe_slug}.{ext}"
        try:
            synth = synthesize_text(
                model=model,
                ref_audio=ref_audio,
                ref_text=ref_text,
                target_text=text,
                output_path=target_file,
                speed=speed,
                cfg=cfg,
                nfe_step=nfe_step,
                seed=seed,
                max_chars=max_chars,
                normalize=normalize,
            )
            results.append(
                {
                    "index": index,
                    "slug": safe_slug,
                    "status": "ok",
                    "output_path": str(synth.output_path),
                    "duration_sec": round(synth.duration_sec, 2),
                    "chunks": synth.chunk_count,
                }
            )
        except Exception as exc:
            results.append({"index": index, "slug": safe_slug, "status": "error", "error": str(exc)})

    return results
