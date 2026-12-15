# Architecture & Model Specifications

`voice-clone-f5-tts-tr` delivers zero-shot Turkish voice cloning and speech synthesis on top of the **F5-TTS (Flow Matching)** non-autoregressive architecture, paired with a zero-dependency Turkish text normalization engine, acoustic quality pre-flight analyzer, unified CLI, and interactive Gradio Web UI.

![Architecture Pipeline](./assets/architecture.svg)

---

## 1. Why Flow Matching (F5-TTS) for Turkish?

| Paradigm | Representative Models | Characteristics |
| :--- | :--- | :--- |
| **Autoregressive LM** | XTTS, Bark, Tortoise | Sequential token sampling; prone to latency spikes, skipped syllables, and drift on agglutinative suffixes. |
| **Score-Based Diffusion** | Grad-TTS, DiffSpeech | High step counts; occasional high-frequency breathiness or metallic shimmer. |
| **Flow Matching (F5-TTS)** | `F5TTS_Base` / `F5TTS_v1_Base` | Learns continuous optimal-transport vector fields from Gaussian noise to mel-spectrograms; deterministic 32-step Euler ODE solving with faithful timbre transfer. |

---

## 2. End-to-End Pipeline

1. **Turkish Text Normalization (`source/voice_clone/phonetics.py`)**
   - Strips Markdown syntax while retaining punctuation needed for prosody.
   - Expands Turkish cardinals (`1.250` -> `bin iki yüz elli`), vowel-harmonized ordinals (`4.` -> `dördüncü`), currencies (`₺`, `$`, `€`), percentages (`%18`), dates (`15.03.2026`), times (`14:30'da`), Roman numerals (`II.`), and protected Turkish abbreviations (`Prof.`, `Dr.`, `T.C.`, `vb.`).
   - Applies longest-first, suffix-aware Turkish phonetic approximations for 48+ technical terms (`API'yi` -> `Eypiyay'yi`, `Next.js'te` -> `Nekst ceyes'te`).
   - Splits long passages into abbreviation-safe, bounded chunks (`<= 220` chars) along sentence, clause, and conjunction boundaries to prevent acoustic attention drift.

2. **Reference Audio QA & Conditioning (`source/voice_clone/clean.py`)**
   - `analyze_reference_audio` inspects duration (`5–12s` sweet spot), sample rate, channel count, RMS loudness, true peak, digital clipping ratio, and estimated SNR (dB).
   - `clean_reference_audio` resamples to F5-TTS native **24 kHz mono PCM-16 WAV**, removes DC offset, applies a 75 Hz 4th-order Butterworth high-pass filter, runs safe adaptive energy VAD trimming, targets `-16 dBFS` RMS under a `-1.0 dBFS` peak ceiling, and adds 15 ms / 25 ms anti-click edge fades.

3. **Neural Synthesis Core (`source/voice_clone/infer.py`)**
   - Loads community Turkish weights from Hugging Face Hub or local files via `CHECKPOINT_PRESETS` (preferring pickle-free `.safetensors`).
   - Runs chunked inference under `torch.inference_mode()` with reproducible seeding (`seed=42`), configurable `speed`, `cfg_strength`, and `nfe_step` (default 32).
   - Auto-selects CUDA, Apple Silicon MPS, or CPU (`resolve_device`).

4. **Mastering & Delivery (`stitch_audio_chunks`, `export_audio`)**
   - Applies 10 ms anti-click edge fades to every synthesized chunk.
   - Inserts sample-rate-accurate `250 ms` calibrated breath pauses between chunks.
   - Exports directly to `.wav` (PCM-16) or transcodes via `ffmpeg` to `.mp3`, `.webm`, `.opus`, or `.ogg` inside isolated temporary directories with graceful WAV fallback.

---

## 3. Supported Turkish Checkpoints

| Preset Key | Hugging Face Repo | Architecture | Format | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `marduk-tr` *(default)* | `marduk-ra/F5-TTS-Turkish` | `F5TTS_Base` | `.safetensors` | 1M-step Turkish checkpoint; pickle-free safe weights. |
| `karayakar-tr` | `Karayakar/F5-TTS-Turkish` | `F5TTS_Base` | `.safetensors` | Common Voice Turkish fine-tune; pickle-free safe weights. |
| `openbible-tr` | `multilingual-tts/F5-TTS-OpenBible-Turkish` | `F5TTS_v1_Base` | `.pt` | OpenBible 24 kHz Turkish checkpoint; verify source trust. |
| Custom Local | `--ckpt-file` + `--vocab-file` | Configurable | `.safetensors` / `.pt` | Load private or newly fine-tuned checkpoints offline. |

---

## 4. Package Module Map

```text
source/
├── voice_clone/
│   ├── __init__.py     # Public API exports
│   ├── phonetics.py    # Turkish TN/ITN normalizer, phonetics, prosody chunker
│   ├── clean.py        # Acoustic QA analyzer + 24 kHz studio cleaner
│   ├── infer.py        # Checkpoint registry, F5-TTS runner, stitching, batch export
│   ├── cli.py          # Unified 7-subcommand CLI + legacy flag compatibility
│   └── ui.py           # 3-tab Gradio Web UI with mandatory consent gate
├── infer.py            # Thin backward-compatible CLI shim
├── clean_audio.py      # Thin backward-compatible cleaner shim
└── requirements.txt    # Pinned base dependency constraints
```
