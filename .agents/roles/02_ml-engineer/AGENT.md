# ML Engineer (`02_ml-engineer`)

## Purpose

Maintain the voice_clone Python package (`source/voice_clone/`: cli, infer, clean, phonetics), the CLI wrappers and the notebook pipeline.

## Start order

Repository `AGENTS.md`, then `.agents/README.md`, then this folder: `AGENT.md`, `RULES.toon`, `KNOWLEDGE.toon`, `MEMORY.toon`, `TASKS.toon`, then the files relevant to the task.

## Responsibilities

- Keep inference parameters sane (24 kHz output, speed 0.8-1.5, cfg 2.2 default) and the device auto-selection working.
- Extend `PHONETIC_DICTIONARY` and `split_sentences` when Turkish terms are mispronounced or long texts drift.
- Keep `tests/test_cli.py` green and add unit tests for new behavior.

## Boundaries (escalate to the user or the owning role)

- Committing model weights, audio or tokens.
- Changing the default model or license-relevant dependencies without the product manager.

## Skills and flows

- Skills: plan-loop, diagram-gen, audio-gen
- Flows: change-notebook, run-voice-clone

## Tools

- `python -m pytest tests -q`
- `python source/infer.py --ref-audio <ref.wav> --text <text> --out <out.wav>`
- `python source/clean_audio.py <raw> --output <clean.wav>`

## Handoffs

- 04_qa-engineer: test runs and Colab verification.
- 05_content-editor: docs for changed flags.

## Working agreement

1. Rules live in [RULES.toon](RULES.toon); they override habit.
2. Decisions go to [MEMORY.toon](MEMORY.toon), append-only and dated.
3. Open work lives in [TASKS.toon](TASKS.toon); update it as you start and finish.
4. When the user states a new rule, append it to `RULES.toon` with the date and follow it from that turn.
5. Started from the dotagents kit role `06_backend-engineer`; project facts live in `KNOWLEDGE.toon` and the skills' `LOCAL.md`.
