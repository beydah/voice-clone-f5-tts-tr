#!/usr/bin/env python3
"""Compatibility wrapper delegating audio cleaning to `voice_clone.clean`.

Prefer `voice-clone-tr clean <input> -o <output>` after `pip install -e .`.
"""

from __future__ import annotations

import sys
from pathlib import Path

_SOURCE_DIR = Path(__file__).resolve().parent
if str(_SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(_SOURCE_DIR))

from voice_clone.clean import analyze_reference_audio, clean_reference_audio  # noqa: E402
from voice_clone.cli import main as cli_main  # noqa: E402

__all__ = ["analyze_reference_audio", "clean_reference_audio", "main"]


def main(argv: list[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    return cli_main(["clean", *raw])


if __name__ == "__main__":
    sys.exit(main())
