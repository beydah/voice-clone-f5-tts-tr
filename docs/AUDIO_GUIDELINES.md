# Audio Recording & Reference Quality Guidelines

Zero-shot F5-TTS voice cloning learns vocal timbre, pitch contour, and articulation directly from a single short recording. Because Flow Matching reproduces **everything** present in the prompt—including room echo, fan hum, or microphone pops—clean reference audio is the #1 factor in studio-grade output.

---

## 1. The 29-Letter Turkish Golden Pangram

Record yourself reading this exact sentence naturally at a steady speaking pace:

> **"Çağdaş projelerde karmaşık sistemleri çözen; özgün, güçlü ve her zaman şeffaf bileşenleri, amaca uygun ve ciddi bir vizyonla tasarlamak gerekir."**

### Why This Pangram Works
- Covers all **29 letters** of the Turkish alphabet (`a b c ç d e f g ğ h ı i j k l m n o ö p r s ş t u ü v y z`), verified automatically by `verify_pangram_coverage()`.
- Naturally spans **8–11 seconds** at standard conversational Turkish cadence—right in F5-TTS's acoustic sweet spot.
- Contains both front/back vowels and voiced/unvoiced fricatives (`ç, ş, j, ğ, v, z`), preventing robotic vowel flattening.

---

## 2. Pre-Flight Quality Targets (`voice-clone-tr analyze`)

Run `voice-clone-tr analyze your_recording.wav` before cloning. The analyzer validates your recording against these thresholds:

| Metric | Optimal Target | Warning / Error Trigger | Why It Matters |
| :--- | :--- | :--- | :--- |
| **Duration** | **5 – 12 seconds** | `< 5s` (warning), `> 12s` (warning), `> 20s` (error) | Under 5s lacks timbre context; over 15–20s crowds F5-TTS's ~30s total context window. |
| **Sample Rate** | **24 kHz** (or 48 kHz) | `< 16 kHz` (warning) | 24 kHz matches Vocos's native output bandwidth without aliasing. |
| **Channels** | **Mono (1 ch)** | Stereo / multi-channel (warning) | Mono eliminates phase cancellation between L/R mics. |
| **Loudness (RMS)** | **-20 to -14 dBFS** | `< -32 dBFS` (warning) | Very quiet clips amplify room floor noise during cloning. |
| **True Peak / Clipping** | **<= -1.0 dBFS (0% clip)** | `> 0.1%` samples at `>= 0.99` (warning) | Clipped transients cause harsh metallic distortion in Vocos. |
| **Estimated SNR** | **>= 18 dB** | `< 12 dB` (warning) | F5-TTS copies ambient fan/AC hum straight into generated speech. |

---

## 3. Recording Environment Checklist

1. **Microphone Distance:** Hold or position the mic **15–20 cm** away at a slight **30° off-axis angle** to eliminate plosive pops (`p`, `b`, `t`).
2. **Room Acoustics:** Record in a soft-furnished room (curtains, rug, bookshelf); avoid tiled or empty rooms with flutter echo.
3. **Noise Floor:** Turn off fans, AC units, and laptop turbo profiles during the 10-second take.
4. **Delivery:** Speak clearly and consistently without whispering or sudden shouting—the cloned voice mirrors your exact energy and pacing.

---

## 4. Reference Transcript Verification (Whisper Tip)

If you use a custom reference clip instead of the Golden Pangram:
- **Verbatim accuracy is mandatory:** Even one omitted word or misspelled Turkish character (`ı` vs `i`, `ş` vs `s`) misaligns text tokens with reference mel frames and causes stuttering or hallucinations.
- **Keep natural punctuation:** Commas and periods tell F5-TTS where breath boundaries occur.
- **Double-check Whisper auto-transcripts:** If you transcribe your clip with `faster-whisper`, inspect the trailing words—Whisper occasionally hallucinates extra phrases on quiet endings.

---

## 5. Automated Studio Cleaning (`voice-clone-tr clean`)

`clean_reference_audio()` applies a deterministic 6-stage DSP pipeline:
1. **Mono 24 kHz Polyphase Resampling** (`scipy.signal.resample_poly`).
2. **DC Offset Removal** (zero-centers microphone bias).
3. **75 Hz 4th-Order Butterworth High-Pass Filter** (removes desk rumble and 50/60 Hz mains hum).
4. **Adaptive Energy VAD Silence Trimming** (removes dead air while protecting initial consonant attacks).
5. **-16 dBFS RMS Normalization with -1.0 dBFS True-Peak Ceiling** (consistent broadcast loudness without clipping).
6. **15 ms Fade-In / 25 ms Fade-Out** (prevents waveform boundary clicks).
