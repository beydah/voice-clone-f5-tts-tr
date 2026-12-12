# video-gen - local overrides

Canonical `SKILL.md` applies, with these project facts.

- Narration for generated videos can be produced with the cloned voice: `python source/infer.py --ref-audio <clean_ref.wav> --file <script.txt> --out <narration.wav> --speed 1.0 --cfg 2.2`.
- Product / project: voice-clone_f5-tts_tr, Turkish zero-shot voice cloning with F5-TTS (Colab T4 notebooks in `colab/`, local CLI in `source/`).
- CTA for demo videos: open the Colab notebook (TR or EN) linked in `docs/USAGE.md`.
- Only clone voices with the speaker's consent and label synthetic speech. Default style: ilkay.
