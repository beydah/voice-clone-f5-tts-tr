#!/usr/bin/env python3
"""Compatibility wrapper delegating to the unified `voice_clone` CLI package.

Prefer installing the package (`pip install -e .`) and running `voice-clone-tr`
or `python -m voice_clone.cli`.
"""

from __future__ import annotations

import sys
from pathlib import Path

_SOURCE_DIR = Path(__file__).resolve().parent
if str(_SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(_SOURCE_DIR))

from voice_clone.cli import main as cli_main  # noqa: E402
from voice_clone.infer import load_model, synthesize_text  # noqa: E402
from voice_clone.phonetics import GOLDEN_PANGRAM, PHONETIC_DICTIONARY, apply_phonetics  # noqa: E402

__all__ = [
    "GOLDEN_PANGRAM",
    "PHONETIC_DICTIONARY",
    "apply_phonetics",
    "load_model",
    "synthesize_text",
    "main",
]


def main(argv: list[str] | None = None) -> int:
    return cli_main(argv)


if __name__ == "__main__":
    sys.exit(main())
