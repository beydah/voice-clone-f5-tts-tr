# AGENTS.md — voice-clone_f5-tts_tr

Turkish zero-shot voice cloning toolkit powered by F5-TTS Flow Matching architecture.

## Directory Structure
- `colab/`: Interactive Google Colab notebooks (`Voice_Cloning_Turkish_F5_TTS_TR.ipynb`, `Voice_Cloning_Turkish_F5_TTS_EN.ipynb`).
- `source/`: Local CLI utilities (`infer.py`, `clean_audio.py`, `requirements.txt`).
- `docs/`: Technical and operational English documentation (`ARCHITECTURE.md`, `USAGE.md`, `AUDIO_GUIDELINES.md`).
- `.agents/`: Agent guidelines and repo contracts.

## Contracts & Standards
- Keep notebooks self-contained and reproducible on free Colab T4 instances.
- Documentation and code comments must be written in English.
- No heavy binaries or cloned model weights stored in Git (use Hugging Face Hub cache).

## Agent surface (`.agents/`)

Layout follows the dotagents kit (`../dotagents`). Read `.agents/README.md` first.

- `roles/`: `01_product-manager`, `02_ml-engineer`, `03_voice-producer`, `04_qa-engineer`, `05_content-editor` (AGENT.md + RULES/KNOWLEDGE/MEMORY/TASKS `.toon`).
- `flows/`: five TOON runbooks (`voice-clone-run`, `notebook-change`, `docs-update`, `daily-cycle`, `agents-maintenance`); check with `python .agents/tools/flow_lint.py --json`.
- `skills/`: ten skills, each with `LOCAL.md` for project facts; canonical copies are synced from the kit with `skill_sync.py`, never edited in place.
- `tools/` and `tests/`: ten read-only tools (`--json`, `status`) and ten pytest files; run `python -m pytest .agents/tests -q -p no:cacheprovider`. Application tests stay in `tests/` (`python -m pytest tests -q`).
- Only clone voices with the speaker's consent; never commit `*.wav`, model weights or Hugging Face tokens.
