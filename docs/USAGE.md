# Usage Guide: Colab, CLI, Gradio UI & Python API

`voice-clone-f5-tts-tr` runs in four modes: zero-setup Google Colab (free T4 GPU), local Python CLI (`voice-clone-tr`), interactive Gradio Web UI, and direct Python library integration.

---

## 1. Google Colab (Fastest Start — Free T4 GPU)

| Workflow | Notebook | Launch |
| :--- | :--- | :--- |
| **Turkish Voice Cloning (TR)** | `colab/Voice_Cloning_Turkish_F5_TTS_TR.ipynb` | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/beydah/voice-clone-f5-tts-tr/blob/main/colab/Voice_Cloning_Turkish_F5_TTS_TR.ipynb) |
| **Turkish Voice Cloning (EN)** | `colab/Voice_Cloning_Turkish_F5_TTS_EN.ipynb` | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/beydah/voice-clone-f5-tts-tr/blob/main/colab/Voice_Cloning_Turkish_F5_TTS_EN.ipynb) |
| **Batch JSON Narration (TR)** | `colab/Batch_Narration_Turkish_F5_TTS_TR.ipynb` | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/beydah/voice-clone-f5-tts-tr/blob/main/colab/Batch_Narration_Turkish_F5_TTS_TR.ipynb) |
| **Song & Poetry Voice Cover (TR)** | `colab/Voice_Cover_Demucs_SeedVC_TR.ipynb` | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/beydah/voice-clone-f5-tts-tr/blob/main/colab/Voice_Cover_Demucs_SeedVC_TR.ipynb) |

> **GPU Tip:** In Colab, select **Runtime -> Change runtime type -> T4 GPU** before running Step 0. On T4 GPU, each sentence synthesizes in ~2–3 seconds instead of several minutes on CPU.

---

## 2. Local Installation

### Prerequisites
- **Python 3.10 – 3.12** (recommended for PyTorch/F5-TTS wheels)
- **CUDA GPU** (NVIDIA) or **Apple Silicon (MPS)** for fast synthesis (CPU works for testing and normalization)
- **`ffmpeg`** on `PATH` (only required for `.mp3`/`.webm`/`.opus` export or `.m4a` input decoding)

### Editable Package Install (Recommended)

```bash
git clone https://github.com/beydah/voice-clone-f5-tts-tr.git
cd voice-clone-f5-tts-tr

# Core CLI + library
pip install -e .

# With interactive Gradio Web UI
pip install -e ".[ui]"

# With test & lint dev tools
pip install -e ".[dev]"
```

Optional Hugging Face token (for faster downloads or gated checkpoints):
```bash
export HF_TOKEN="hf_your_token_here"
```

---

## 3. Unified CLI (`voice-clone-tr`)

### A. Preview Turkish Normalization & Chunking (CPU-Only, Instant)
```bash
voice-clone-tr normalize \
  --text "Prof. Dr. Ahmet Yılmaz 15.03.2026 saat 14:30'da %18 KDV ile 1.250,50 ₺ bütçeli API'yi sundu." \
  --chunks
```

### B. Inspect Reference Audio Quality Before Cloning
```bash
voice-clone-tr analyze my_voice.wav
voice-clone-tr analyze my_voice.wav --json
```

### C. Clean & Normalize a Raw Reference Recording (24 kHz Studio WAV)
```bash
voice-clone-tr clean raw_recording.m4a -o clean_ref.wav --sr 24000
```

### D. Synthesize Zero-Shot Turkish Speech
```bash
voice-clone-tr synthesize \
  --ref clean_ref.wav \
  --text "Yapay zeka ve PyTorch ile %100 yerel Türkçe ses klonlama." \
  --checkpoint marduk-tr \
  --speed 1.0 \
  --cfg 2.2 \
  --nfe-step 32 \
  --out speech.wav
```

### E. Long Article or Markdown File to WebM Opus / MP3
```bash
voice-clone-tr synthesize \
  --ref raw_recording.wav \
  --clean-ref \
  --file article.md \
  --out narration.webm \
  --speed 1.05
```

### F. Batch Narration from JSON Manifest
```bash
voice-clone-tr batch \
  --manifest examples/sample_batch.json \
  --ref clean_ref.wav \
  --out-dir outputs/ \
  --format wav
```

### G. List Checkpoints & Launch Gradio Web UI
```bash
voice-clone-tr checkpoints
voice-clone-tr ui --host 127.0.0.1 --port 7860
```

*(Backward compatibility: legacy calls like `python source/infer.py --ref-audio clean_ref.wav --text "..." --out out.wav` and `python -m voice_clone.cli --ref sample.wav --text "..."` continue to work without changes.)*

---

## 4. Python Library API

```python
from voice_clone import (
    GOLDEN_PANGRAM,
    analyze_reference_audio,
    clean_reference_audio,
    load_model,
    normalize_turkish_text,
    synthesize_text,
)

# 1. Inspect & clean reference recording
report = analyze_reference_audio("raw.wav")
print(report.status, report.issues)
clean_wav = clean_reference_audio("raw.wav", "clean.wav", target_sr=24000)

# 2. Preview Turkish normalization
print(normalize_turkish_text("Saat 14:30'da %18 KDV ile 1.250,50 ₺."))

# 3. Synthesize speech
model, device = load_model(device="auto", checkpoint="marduk-tr")
result = synthesize_text(
    model=model,
    ref_audio=clean_wav,
    ref_text=GOLDEN_PANGRAM,
    target_text="Merhaba! Bu kayıt F5-TTS Türkçe ile sentezlendi.",
    output_path="output.wav",
)
print(f"Saved {result.output_path} ({result.duration_sec:.1f}s, RTF={result.rtf:.2f})")
```

---

## 5. Reference Audio Recording & Quality Guidelines

Zero-shot F5-TTS reproduces **everything** in the reference prompt—including echo, fan hum, or microphone pops. Record the **29-letter Turkish Golden Pangram** cleanly at a steady conversational pace:

> *"Çağdaş projelerde karmaşık sistemleri çözen; özgün, güçlü ve her zaman şeffaf bileşenleri, amaca uygun ve ciddi bir vizyonla tasarlamak gerekir."*

| Metric (`voice-clone-tr analyze`) | Optimal Target | Warning / Error | Notes |
| :--- | :--- | :--- | :--- |
| **Duration** | **5 – 12 seconds** | `< 5s` / `> 12s` / `> 20s` | Best timbre coverage without crowding F5-TTS's ~30s total context window. |
| **Sample Rate & Channels** | **24 kHz Mono** | `< 16 kHz` / Stereo | Matches Vocos native 24 kHz output without phase cancellation. |
| **Loudness & Peak** | **-20 to -14 dBFS** / **0% clip** | `< -32 dBFS` / `> 0.1%` clip | `voice-clone-tr clean` targets `-16 dBFS` RMS with a `-1.0 dBFS` ceiling. |
| **Estimated SNR** | **>= 18 dB** | `< 12 dB` | Keep mic 15–20 cm off-axis (30°), avoid AC/fan hum and tiled echo. |

- **Verbatim Transcript Rule (Whisper Tip):** Ensure `--ref-text` matches every word and punctuation mark spoken in the clip (including `ı`/`i`, `ş`/`s`). If transcribing with `faster-whisper`, manually inspect trailing words for hallucinated text on quiet endings.

---

## 6. Troubleshooting

- **`ffmpeg unavailable or failed`**: Install FFmpeg (`winget install Gyan.FFmpeg` / `brew install ffmpeg` / `sudo apt install ffmpeg`). Without FFmpeg, the CLI cleanly saves a `.wav` fallback instead of crashing.
- **Stuttering or skipped words**: Check that `--ref-text` matches the reference audio **word-for-word** (including punctuation), and run `voice-clone-tr analyze` to verify duration is between **5 and 12 seconds**.
- **Slow CPU inference**: Pass `--nfe-step 16` for faster drafts on CPU, or run in the free Google Colab T4 GPU notebooks.
