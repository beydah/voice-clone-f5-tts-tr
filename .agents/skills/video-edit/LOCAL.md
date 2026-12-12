# video-edit - local overrides

Canonical `SKILL.md` applies, with these project facts.

- Typical use here: lay a cloned Turkish narration (`python source/infer.py --ref-audio <clean_ref.wav> --file <script.txt> --out <narration.wav>`) over recorded footage, e.g. the voice-cover demo in `samples/voice-cover_fatih-sultan-mehmet_2026-11-11/`.
- Check the reference first with `python .agents/tools/audio_reference_check.py <ref.wav> --json`; a failing reference produces drift that editing cannot fix.
- Disclose synthetic voice in captions or descriptions when the voice belongs to a real person; use only voices whose owner consented.
- Edits and renders go to `skills/video-edit/outputs/` (git-ignored).
