# Changelog

All notable changes to `voice-clone-f5-tts-tr` are documented in this file. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.0.0] — 2026-12-15

### Added
- **Installable Python Package (`pyproject.toml`):** Standard `setuptools` packaging (`pip install -e .`, optional `.[ui]` and `.[dev]` extras) exposing the `voice-clone-tr` console script.
- **Zero-Dependency Turkish TTS Text Normalizer (`source/voice_clone/phonetics.py`):**
  - Full integer-to-Turkish words (`0` to trillions, negatives, proper `yüz`/`bin` omission).
  - Vowel-harmonized Turkish ordinals with consonant mutation (`4.` -> `dördüncü`).
  - Currencies (`₺`/`TL`, `$`/`USD`, `€`/`EUR`), percentages (`%18,5`), dates (`15.03.2026`), times (`14:30'da`), Roman ordinals (`II.`), and protected abbreviations (`Prof.`, `Dr.`, `T.C.`, `vb.`).
  - 48+ longest-first, suffix-aware foreign technical phonetics (`API'yi`, `Next.js'te`, `GitHub'ta`).
  - Markdown stripping and abbreviation-safe bounded prosody chunking (`<= 220` chars).
- **Reference Audio Quality Pre-Flight Analyzer (`analyze_reference_audio`):** Computes duration, sample rate, channels, RMS dBFS, true peak dBFS, clipping percentage, and estimated SNR (dB) with actionable warnings.
- **Multi-Checkpoint Registry (`CHECKPOINT_PRESETS`):** Supports `marduk-tr` (default SafeTensors), `karayakar-tr` (SafeTensors), `openbible-tr`, and custom local `--ckpt-file` / `--vocab-file` loading.
- **Unified 7-Subcommand CLI (`voice-clone-tr`):** `synthesize`, `clean`, `analyze`, `normalize`, `batch`, `checkpoints`, and `ui` — while maintaining 100% backward compatibility with legacy flat flags.
- **Interactive 3-Tab Gradio Web UI (`source/voice_clone/ui.py`):** Zero-Shot Cloning (with mandatory speaker consent gate), CPU-only Turkish Normalizer Playground, and Reference Audio Studio.
- **General-Purpose Batch Workflow:** Added anonymized `examples/sample_batch.json` and `colab/Batch_Narration_Turkish_F5_TTS_TR.ipynb`; organized `colab/Voice_Cover_Demucs_SeedVC_TR.ipynb`.
- **Comprehensive Test Suite & Docs:** 42 fast GPU-free `pytest` tests across 5 test modules, Matte Carbon `docs/assets/architecture.svg`, and `docs/ETHICS_AND_SECURITY.md`.

### Fixed
- Fixed broken 404 Google Colab links (`voice-clone_f5-tts_tr` / `ses-klonlama-turkce-f5-tts` -> `voice-clone-f5-tts-tr`) across `README.md`, `docs/USAGE.md`, and Colab notebooks.
- Eliminated code drift and missing `Any` import in `source/infer.py` and `source/clean_audio.py` by delegating cleanly to `voice_clone`.
- Fixed `clean_reference_audio` directory creation order, temp-file leaks (`TemporaryDirectory`), short/silent clip `np.percentile` crash, and switched default output to native 24 kHz mono WAV with `-16 dBFS` RMS normalization.
- Fixed `synthesize_text` breath-pause sample-rate mismatch and added 10 ms anti-click chunk fades plus `ffmpeg` export fallback.
- Removed personal blog narration corpus (`colab/blog_narration_corpus.json`) from public repository tracking.
