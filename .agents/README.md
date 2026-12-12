# voice-clone_f5-tts_tr agent workspace

Read the root `AGENTS.md` and `README.md` first. Layout follows the dotagents kit (TOON roles and flows).

| Area | Contents |
| --- | --- |
| `flows/` | 5 runbooks: `voice-clone-run`, `notebook-change`, `docs-update`, `daily-cycle`, `agents-maintenance` |
| `roles/` | 5 roles: `01_product-manager`, `02_ml-engineer`, `03_voice-producer`, `04_qa-engineer`, `05_content-editor` |
| `skills/` | 10 skills: `welcome`, `sup`, `goodbye`, `plan-loop`, `content-loop`, `diagram-gen`, `video-gen`, `audio-gen`, `video-edit` (kit copies) and `knowledge-artifacts` (repo-only); each has `LOCAL.md` |
| `tools/` | 10 read-only tools: `audio_reference_check.py` (reference WAV vs. `docs/AUDIO_GUIDELINES.md`) and kit tools `agents_layout_audit`, `daily_git_activity`, `flow_lint`, `flow_run`, `role_contract_audit`, `skill_lint`, `skill_sync`, `tools_audit`, `toon_convert`; helper `_toon.py` |
| `tests/` | 10 static pytest files, one per tool (`pytest.ini` registers `static` and `live`) |

Size contract: exactly 5 flows and 5 roles; skills, tools and tests each a multiple of 5. Check with
`python .agents/tools/agents_layout_audit.py --root . --consumer --json`. Skill outputs and state are git-ignored.
