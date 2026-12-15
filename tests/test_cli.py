"""Unit tests for unified CLI subcommands, legacy flag compatibility, and shims."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from voice_clone.cli import build_parser, build_subcommand_parser, main


def test_legacy_cli_parser_required_args_and_defaults() -> None:
    parser = build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["--text", "Deneme"])

    args = parser.parse_args(["--text", "Deneme", "--ref", "sample.wav"])
    assert args.text == "Deneme"
    assert args.ref == Path("sample.wav")
    assert args.speed == 1.0
    assert args.cfg == 2.2
    assert args.device == "auto"

    # Also accepts --ref-audio alias from legacy source/infer.py
    args_alias = parser.parse_args(["--text", "Deneme", "--ref-audio", "sample.wav"])
    assert args_alias.ref == Path("sample.wav")


def test_subcommand_cli_normalize_json(capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["normalize", "--text", "Saat 14:30'da %18 KDV ile 100 ₺.", "--json"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert "on dört otuzda" in payload["normalized"]
    assert "yüzde on sekiz" in payload["normalized"]
    assert "yüz lira" in payload["normalized"]
    assert payload["chunk_count"] >= 1


def test_subcommand_cli_checkpoints_json(capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["checkpoints", "--json"])
    assert code == 0
    presets = json.loads(capsys.readouterr().out)
    keys = {p["key"] for p in presets}
    assert {"marduk-tr", "karayakar-tr", "openbible-tr"}.issubset(keys)


def test_subcommand_cli_clean_and_analyze(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    t = np.linspace(0, 7.0, 24000 * 7, endpoint=False)
    sig = (0.2 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
    raw = tmp_path / "raw.wav"
    sf.write(str(raw), sig, 24000)

    cleaned = tmp_path / "clean.wav"
    assert main(["clean", str(raw), "-o", str(cleaned), "--sr", "24000"]) == 0
    assert cleaned.is_file()
    capsys.readouterr()

    assert main(["analyze", str(cleaned), "--json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["sample_rate"] == 24000
    assert report["channels"] == 1
    assert report["status"] in ("optimal", "warning")


def test_subcommand_parser_accepts_ui_and_batch() -> None:
    parser = build_subcommand_parser()
    ui_args = parser.parse_args(["ui", "--host", "127.0.0.1", "--port", "7861"])
    assert ui_args.command == "ui"
    assert ui_args.port == 7861

    batch_args = parser.parse_args(
        ["batch", "--manifest", "examples/sample_batch.json", "--ref", "ref.wav"]
    )
    assert batch_args.command == "batch"
    assert batch_args.audio_format == "wav"


def test_legacy_source_shims_import_cleanly() -> None:
    root = Path(__file__).resolve().parent.parent
    for script in (root / "source" / "infer.py", root / "source" / "clean_audio.py"):
        spec = importlib.util.spec_from_file_location(f"shim_{script.stem}", script)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        assert callable(module.main)
