# audio-gen - local overrides

Canonical `SKILL.md` applies, with these project facts.

- In this repository the voice itself comes from F5-TTS zero-shot cloning (`source/infer.py`, 24 kHz output); use `audio-gen` only for music beds and sound effects placed under a cloned narration.
- Keep beds at least 12 dB below the narration so Turkish consonants stay intelligible; never process the reference sample with the bed.
- Generated beds and mixes go to `skills/audio-gen/outputs/` (git-ignored); `*.wav` is git-ignored repository-wide, so finished samples are shared via Hugging Face or releases, not Git.
