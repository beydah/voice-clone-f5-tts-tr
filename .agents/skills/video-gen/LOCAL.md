# video-gen - local overrides

Canonical `SKILL.md` applies, with these project facts.

- Narration for generated videos can be produced with the cloned voice: `python source/infer.py --ref-audio <clean_ref.wav> --file <script.txt> --out <narration.wav> --speed 1.0 --cfg 2.2`.
- Product / project: voice-clone_f5-tts_tr, Turkish zero-shot voice cloning with F5-TTS (Colab T4 notebooks in `colab/`, local CLI in `source/`).
- CTA for demo videos: open the Colab notebook (TR or EN) linked in `docs/USAGE.md`.
- Only clone voices with the speaker's consent and label synthetic speech. Default style: ilkay.

## -edit mode (eski video-edit LOCAL.md)

### video-edit - local overrides

Canonical `SKILL.md` applies, with these project facts.

- Typical use here: lay a cloned Turkish narration (`python source/infer.py --ref-audio <clean_ref.wav> --file <script.txt> --out <narration.wav>`) over recorded footage, e.g. the voice-cover demo in `samples/voice-cover_fatih-sultan-mehmet_2026-11-11/`.
- Check the reference first with `python .agents/tools/audio_reference_check.py <ref.wav> --json`; a failing reference produces drift that editing cannot fix.
- Disclose synthetic voice in captions or descriptions when the voice belongs to a real person; use only voices whose owner consented.
- Edits and renders go to `skills/video-gen/outputs/` (git-ignored).
