# AGENTS.md — voice-clone-f5-tts-tr

Turkish zero-shot voice cloning toolkit powered by F5-TTS Flow Matching architecture.

## Directory Structure
- `pyproject.toml`: Installable package (`voice-clone-f5-tts-tr`), `voice-clone-tr` CLI script, `[ui]` and `[dev]` extras.
- `source/voice_clone/`: Modular package (`phonetics.py`, `clean.py`, `infer.py`, `cli.py`, `ui.py`); `source/infer.py` and `source/clean_audio.py` are thin shims.
- `colab/`: Four self-contained Google Colab T4 notebooks (`Voice_Cloning_Turkish_F5_TTS_TR.ipynb`, `Voice_Cloning_Turkish_F5_TTS_EN.ipynb`, `Batch_Narration_Turkish_F5_TTS_TR.ipynb`, `Voice_Cover_Demucs_SeedVC_TR.ipynb`).
- `examples/`: Anonymized `sample_batch.json` manifest for batch synthesis.
- `docs/`: Five UPPERCASE guides (`ARCHITECTURE.md`, `USAGE.md`, `AUDIO_GUIDELINES.md`, `ETHICS_AND_SECURITY.md`, `CHANGELOG.md`) and `docs/assets/` (`banner.svg`, `architecture.svg`, `social-preview.png`).
- `tests/`: Five GPU-free pytest modules (`python -m pytest tests -v`).
- `.agents/`: Agent roles, flows, skills, read-only tools, and contract tests.

## Contracts & Standards
- Keep notebooks self-contained and reproducible on free Colab T4 instances; use hyphenated `beydah/voice-clone-f5-tts-tr` URLs everywhere.
- Documentation and code comments must be written in English (Turkish prose allowed for Turkish NLP/TTS examples and TR notebooks).
- No heavy binaries, voice recordings (`*.wav`, `*.mp3`, `*.m4a`), secrets (`.env`), or cloned model weights stored in Git (use Hugging Face Hub cache).
- Prefer `.safetensors` checkpoints over pickle `.pt` files; enforce explicit speaker consent in interactive UIs.

## Agent surface (`.agents/`)

Layout follows the dotagents kit (`../dotagents`). Read `.agents/README.md` first.

- `roles/`: `01_product-manager`, `02_ml-engineer`, `03_voice-producer`, `04_qa-engineer`, `05_content-editor` (AGENT.md + RULES/KNOWLEDGE/MEMORY/TASKS `.toon`).
- `flows/`: five TOON runbooks (`voice-clone-run`, `notebook-change`, `docs-update`, `daily-cycle`, `agents-maintenance`); check with `python .agents/tools/flow_lint.py --json`.
- `skills/`: canonical copies are synced from `../dotagents` via `skill_sync.py --project . --prune`, never edited in place.
- `tools/` and `tests/`: ten read-only tools (`--json`, `status`) and ten pytest files; run `python -m pytest .agents/tests -q -p no:cacheprovider`. Application tests stay in `tests/` (`python -m pytest tests -q`).
- Only clone voices with the speaker's consent; never commit `*.wav`, model weights or Hugging Face tokens.
