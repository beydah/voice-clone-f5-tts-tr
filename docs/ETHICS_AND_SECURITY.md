# Ethics, Consent & Security Policy

Voice synthesis and zero-shot voice cloning carry serious legal, privacy, and software-security responsibilities. By using `voice-clone-f5-tts-tr`, you agree to follow both the ethical usage rules and the PyTorch security practices documented below.

---

## 1. Mandatory Speaker Consent & Biometric Data Notice

Human voice recordings constitute **biometric personal data** under Turkish **KVKK (Law No. 6698)**, EU **GDPR**, and comparable privacy regulations worldwide.

- **Explicit Consent Only:** Only clone **your own voice** or a speaker's voice for which you hold **explicit, informed, and documented consent**.
- **Built-In UI Gate:** The bundled Gradio Web UI enforces an explicit consent confirmation checkbox (`validate_consent()`) before allowing synthesis.
- **Disclosure & Attribution:** When publishing synthetic audio (podcasts, videos, automated narrations, demos), disclose clearly that the voice is AI-generated.

### Strictly Prohibited Uses
- Impersonating any individual without explicit authorization.
- Fraud, social engineering, voice phishing ("vishing"), or bypassing voice biometric authentication.
- Political disinformation, defamation, harassment, or non-consensual synthetic media.

> **Disclaimer:** This repository is provided for educational, accessibility, creative, and research purposes. The authors assume no liability for misuse; end users carry sole legal responsibility for compliance with local laws and third-party rights.

---

## 2. Code License vs. Model Weights License

- **Repository Source Code:** Licensed under the **MIT License** (see `LICENSE`).
- **Pretrained Model Checkpoints:** Community F5-TTS weights downloaded from Hugging Face (`marduk-ra/F5-TTS-Turkish`, `Karayakar/F5-TTS-Turkish`, `multilingual-tts/F5-TTS-OpenBible-Turkish`) and upstream `SWivid/F5-TTS` carry their **own separate model licenses** (commonly `CC-BY-NC 4.0` or custom research terms). Verify each checkpoint's Hugging Face model card before commercial deployment.

---

## 3. PyTorch & Model Deserialization Security

Legacy PyTorch checkpoints (`.pt`, `.pth`, `.ckpt`) rely on Python's `pickle` format, which can execute arbitrary code when loaded from untrusted sources.

### Security Controls in This Repository
1. **SafeTensors by Default:** Both primary presets (`marduk-tr` and `karayakar-tr`) load **`.safetensors`** weights, eliminating pickle-based Remote Code Execution (RCE) risks.
2. **Explicit `.pt` Warning:** Presets using `.pt` files (`openbible-tr`) are explicitly tagged `"format": "pt"` in `CHECKPOINT_PRESETS`. Never load `.pt`/`.pth` checkpoints from untrusted third-party mirrors, and always run PyTorch `>= 2.2` (preferring `2.6+` where `torch.load(..., weights_only=True)` is enforced by default).
3. **Local-Only Web UI Binding:** `voice-clone-tr ui` binds strictly to `127.0.0.1` by default (`share=False`) so your microphone uploads and synthesis endpoints are never exposed on public networks unintentionally.
4. **Zero Committed Secrets or Voice Samples:** `.gitignore` blocks `.env`, `.env.local`, `*.wav`, `*.mp3`, `*.m4a`, and `*.ogg` so neither Hugging Face tokens nor private voice recordings are accidentally pushed to Git.
5. **Subprocess Safety:** All `ffmpeg` export calls use explicit argument lists (`subprocess.run([...], shell=False)`) inside isolated `tempfile.TemporaryDirectory()` folders.

---

## 4. Reporting Security Vulnerabilities

If you discover a security vulnerability (such as unsafe checkpoint loading, command injection, or path traversal):
1. Do **not** disclose exploit details in a public GitHub Issue.
2. Report privately via GitHub Security Advisories (`Security -> Report a vulnerability`) or email `work@beydahsaglam.com` with reproduction details.
3. We aim to acknowledge reports within **72 hours** and ship a patched release promptly.
