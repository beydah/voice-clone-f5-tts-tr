"""Contract tests for Gradio UI consent guard, notebooks, and example batch manifest."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from voice_clone.ui import inspect_audio_json, preview_normalization, validate_consent

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_ui_consent_gate_blocks_without_explicit_confirmation() -> None:
    with pytest.raises(ValueError, match="Explicit speaker consent"):
        validate_consent(False)
    validate_consent(True)


def test_ui_cpu_helpers_work_without_gradio() -> None:
    normalized, chunks = preview_normalization("Bütçe %18 KDV ile 100 ₺ oldu. API hazır.")
    assert "yüzde on sekiz" in normalized
    assert "Eypiyay" in normalized
    assert "[1]" in chunks

    idle_json = json.loads(inspect_audio_json(None))
    assert idle_json["status"] == "idle"


def test_all_colab_notebooks_are_valid_json_with_working_repo_urls() -> None:
    notebooks = sorted((REPO_ROOT / "colab").glob("*.ipynb"))
    assert len(notebooks) == 4
    for nb_path in notebooks:
        raw = nb_path.read_text(encoding="utf-8")
        nb = json.loads(raw)
        assert nb.get("nbformat") == 4
        assert len(nb.get("cells", [])) >= 3
        assert "voice-clone_f5-tts_tr" not in raw, f"Broken underscore URL in {nb_path.name}"
        assert "ses-klonlama-turkce-f5-tts" not in raw, f"Stale repo URL in {nb_path.name}"


def test_sample_batch_manifest_is_valid() -> None:
    manifest_path = REPO_ROOT / "examples" / "sample_batch.json"
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert isinstance(data, list)
    assert len(data) >= 3
    for item in data:
        assert item["slug"]
        assert item["text"]
