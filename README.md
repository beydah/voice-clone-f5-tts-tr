<div align="center">

<img src="./docs/assets/banner.svg" alt="voice-clone-f5-tts-tr" width="100%" />

# 🎙️ voice-clone-f5-tts-tr

**Zero-shot Turkish voice cloning in 10 seconds with F5-TTS Flow Matching, Turkish text normalization, audio QA, CLI & Gradio Studio.**

[![Open In Colab (TR)](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/beydah/voice-clone-f5-tts-tr/blob/main/colab/Voice_Cloning_Turkish_F5_TTS_TR.ipynb)
[![Open In Colab (EN)](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/beydah/voice-clone-f5-tts-tr/blob/main/colab/Voice_Cloning_Turkish_F5_TTS_EN.ipynb)
[![Batch Narration (TR)](https://img.shields.io/badge/Colab-Batch%20Narration%20TR-F9AB00?style=flat&logo=googlecolab&logoColor=white)](https://colab.research.google.com/github/beydah/voice-clone-f5-tts-tr/blob/main/colab/Batch_Narration_Turkish_F5_TTS_TR.ipynb)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat&logo=python&logoColor=white)](pyproject.toml)
[![Tests](https://img.shields.io/badge/Tests-42%20passing-22c55e?style=flat)](tests/)
[![License: MIT](https://img.shields.io/badge/License-MIT-zinc.svg)](LICENSE)

</div>

---

> [!IMPORTANT]
> **Ethics, Consent & PyTorch Security Notice**
> 1. **Explicit Consent Only:** Voice recordings are biometric data (KVKK / GDPR). Only clone your own voice or a speaker's voice with explicit, documented permission. Never use synthetic audio for impersonation, fraud, or deception.
> 2. **SafeTensors by Default:** Default checkpoints (`marduk-tr`, `karayakar-tr`) use pickle-free `.safetensors` weights. Never load untrusted `.pt`/`.pth` checkpoints. See [docs/ETHICS_AND_SECURITY.md](docs/ETHICS_AND_SECURITY.md).

---

## ⚡ Why `voice-clone-f5-tts-tr`?

Raw neural TTS models fail on real-world Turkish text—stumbling on `1.250,50 ₺`, `%18`, `14:30'da`, `Prof. Dr.`, `API'yi`, or noisy phone recordings. This toolkit wraps **F5-TTS Flow Matching** into a complete, reproducible Turkish speech studio:

- **Zero-Dependency Turkish Text Normalizer:** Converts numbers, vowel-harmonized ordinals (`4.` → `dördüncü`), currencies (`₺`/`$`/`€`), percentages, dates, times, Roman numerals, abbreviations, and 48+ suffix-aware technical terms (`API'yi` → `Eypiyay'yi`) before synthesis.
- **Abbreviation-Safe Prosody Chunker:** Bounds chunks to `<= 220` chars along sentence, clause, and conjunction boundaries without splitting on `Prof. Dr.`, `T.C.`, or `Next.js`.
- **Pre-Flight Audio Quality Analyzer & 24 kHz Cleaner:** Diagnoses duration (`5–12s`), RMS loudness, peak clipping, and SNR before running 75 Hz Butterworth filtering, adaptive VAD trimming, and `-16 dBFS` broadcast mastering.
- **Multi-Checkpoint Support:** Switch seamlessly between `marduk-tr` (SafeTensors), `karayakar-tr` (SafeTensors), `openbible-tr`, or offline local weights.
- **4 Ways to Run:** Free Google Colab T4 notebooks (TR/EN/Batch/Cover), installable `voice-clone-tr` CLI (7 subcommands), 3-tab Gradio Web UI (with consent gate), or clean Python API.

---

## 🤖 AI Agent Quick-Setup Prompt

Copy and paste this prompt into **Claude Code, Codex, Cursor, or Antigravity** to inspect, install, and verify the toolkit locally:

```text
Inspect https://github.com/beydah/voice-clone-f5-tts-tr, clone it locally, install the editable package (`pip install -e ".[dev,ui]"`), run `python -m pytest tests -v` to verify all unit tests pass, then run `voice-clone-tr normalize --text "Prof. Dr. Ahmet Yılmaz 15.03.2026 saat 14:30'da %18 KDV ile 1.250,50 ₺ bütçeli API'yi tanıttı." --chunks` and show me the output.
```

---

## 🏗️ Architecture Pipeline

<img src="./docs/assets/architecture.svg" alt="voice-clone-f5-tts-tr architecture pipeline" width="100%" />

---

## 🔤 Turkish Text Normalization Showcase

| Raw Turkish Input | Normalized Spoken Output (`voice-clone-tr normalize`) |
| :--- | :--- |
| `Prof. Dr. Ahmet Yılmaz T.C. kurumunda.` | `Profesör Doktor Ahmet Yılmaz Te Ce kurumunda.` |
| `15.03.2026 saat 14:30'da buluşalım.` | `on beş mart iki bin yirmi altı saat on dört otuzda buluşalım.` |
| `Bütçe %18 KDV ile 1.250,50 ₺ oldu.` | `Bütçe yüzde on sekiz KDV ile bin iki yüz elli lira elli kuruş oldu.` |
| `4. aşama ve II. bölüm hazır.` | `dördüncü aşama ve ikinci bölüm hazır.` |
| `Next.js'te API'yi JSON'dan çekip PyTorch ile çalıştırdık.` | `Nekst ceyes'te Eypiyay'yi Ceysın'dan çekip Paytorç ile çalıştırdık.` |

---

## 🚀 Quick Start

### 1. Google Colab (Zero Setup — Free T4 GPU)

| Workflow | Description | Launch |
| :--- | :--- | :--- |
| **Voice Cloning (TR)** | Interactive 5-step Turkish zero-shot cloning studio | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/beydah/voice-clone-f5-tts-tr/blob/main/colab/Voice_Cloning_Turkish_F5_TTS_TR.ipynb) |
| **Voice Cloning (EN)** | English-guided interface for Turkish zero-shot synthesis | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/beydah/voice-clone-f5-tts-tr/blob/main/colab/Voice_Cloning_Turkish_F5_TTS_EN.ipynb) |
| **Batch Narration (TR)** | Synthesize a JSON manifest into WAV/MP3/WebM + ZIP download | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/beydah/voice-clone-f5-tts-tr/blob/main/colab/Batch_Narration_Turkish_F5_TTS_TR.ipynb) |
| **Song & Poetry Cover (TR)** | Zero-shot vocal separation & voice conversion (Demucs + Seed-VC) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/beydah/voice-clone-f5-tts-tr/blob/main/colab/Voice_Cover_Demucs_SeedVC_TR.ipynb) |

### 2. Local CLI & Gradio Web UI

```bash
# 1. Clone and install editable package (+ optional Gradio UI)
git clone https://github.com/beydah/voice-clone-f5-tts-tr.git
cd voice-clone-f5-tts-tr
pip install -e ".[ui]"

# 2. Preview Turkish text normalization & prosody chunking (CPU-only, instant)
voice-clone-tr normalize --text "Saat 14:30'da %18 KDV ile 1.250,50 ₺." --chunks

# 3. Analyze & clean your 8–12s reference recording (24 kHz studio mono WAV)
voice-clone-tr analyze my_voice.wav
voice-clone-tr clean my_voice.wav -o clean_ref.wav

# 4. Clone & synthesize Turkish speech (.wav / .mp3 / .webm)
voice-clone-tr synthesize \
  --ref clean_ref.wav \
  --text "Merhaba! Bu konuşma F5-TTS Türkçe ile yerel olarak sentezlendi." \
  --checkpoint marduk-tr \
  --out speech.wav

# 5. Or launch the 3-tab Gradio Web UI locally (127.0.0.1:7860)
voice-clone-tr ui --port 7860
```

### 3. Batch Synthesis from JSON Manifest

```bash
voice-clone-tr batch \
  --manifest examples/sample_batch.json \
  --ref clean_ref.wav \
  --out-dir outputs/ \
  --format wav
```

---

## 🎯 Supported Turkish Checkpoints

| Preset | Hugging Face Repository | Arch | Format | Safety |
| :--- | :--- | :--- | :--- | :--- |
| `marduk-tr` *(default)* | `marduk-ra/F5-TTS-Turkish` | `F5TTS_Base` | `.safetensors` | Pickle-free |
| `karayakar-tr` | `Karayakar/F5-TTS-Turkish` | `F5TTS_Base` | `.safetensors` | Pickle-free |
| `openbible-tr` | `multilingual-tts/F5-TTS-OpenBible-Turkish` | `F5TTS_v1_Base` | `.pt` | Verify source trust |
| Custom | `--ckpt-file` + `--vocab-file` | Configurable | Local file | User-supplied |

Run `voice-clone-tr checkpoints` to inspect all presets programmatically.

---

## 🗣️ 29-Letter Turkish Golden Pangram

Read this single 8–11 second sentence cleanly to capture every consonant and vowel in Turkish (`a–z`, including `ç, ğ, ı, ö, ş, ü`):

> *"Çağdaş projelerde karmaşık sistemleri çözen; özgün, güçlü ve her zaman şeffaf bileşenleri, amaca uygun ve ciddi bir vizyonla tasarlamak gerekir."*

---

## 📁 Repository Layout

```text
voice-clone-f5-tts-tr/
├── pyproject.toml                       # Editable package, CLI entrypoint & extras ([ui], [dev])
├── source/
│   ├── voice_clone/                     # Core package (phonetics, clean, infer, cli, ui)
│   ├── infer.py & clean_audio.py        # Backward-compatible thin CLI shims
│   └── requirements.txt                 # Base dependency constraints
├── colab/                               # 4 self-contained Google Colab T4 notebooks
├── examples/
│   └── sample_batch.json                # Anonymized Turkish batch narration manifest
├── tests/                               # 5 GPU-free pytest suites (42 unit tests)
├── docs/                                # 5 technical guides + Matte Carbon SVG/PNG assets
└── LICENSE                              # MIT License (code only; check model cards for weights)
```

---

## 📖 Documentation

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — Flow Matching DiT pipeline, Turkish TN/ITN design, and module map.
- [docs/USAGE.md](docs/USAGE.md) — Colab notebooks, `voice-clone-tr` CLI subcommands, Gradio UI, and Python API.
- [docs/AUDIO_GUIDELINES.md](docs/AUDIO_GUIDELINES.md) — 5–12s sweet spot, acoustic QA thresholds, Whisper verification, and 29-letter pangram.
- [docs/ETHICS_AND_SECURITY.md](docs/ETHICS_AND_SECURITY.md) — Consent policy, KVKK/GDPR biometric notice, SafeTensors & PyTorch security.
- [docs/CHANGELOG.md](docs/CHANGELOG.md) — Version history and `v1.0.0` release notes.

---

## 📜 License

Source code is released under the **MIT License** — see [LICENSE](LICENSE). Community pretrained model weights are governed by their respective Hugging Face model cards.
