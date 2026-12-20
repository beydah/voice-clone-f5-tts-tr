"""Compute relative luminance contrast between two sRGB hex colors."""
import argparse
import json
from pathlib import Path


def _toon():
    """Import the stdlib TOON codec. Lookup order: this skill's scripts/, the sibling
    welcome skill (scripts/_toon.py, always installed), then a parent kit's tools/_toon.py."""
    import importlib.util
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    cands = [os.path.join(here, "_toon.py"),
             os.path.join(os.path.dirname(os.path.dirname(here)), "welcome", "scripts", "_toon.py")]
    d = here
    for _ in range(8):
        cands.append(os.path.join(d, "tools", "_toon.py"))
        d = os.path.dirname(d)
    for cand in cands:
        if os.path.isfile(cand):
            spec = importlib.util.spec_from_file_location("_toon", cand)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise RuntimeError("TOON codec not found: install the welcome skill next to this one.")


def read_data(path):
    """Read a .toon or .json file into Python data."""
    text = Path(path).read_text(encoding="utf-8")
    return _toon().loads(text) if str(path).endswith(".toon") else json.loads(text)


def calculate(data):
    def luminance(color):
        rgb = bytes.fromhex(color.removeprefix("#"))
        if len(rgb) != 3:
            raise ValueError("Expected six hex digits")
        def linear(x):
            return x / 12.92 if x <= .04045 else ((x+.055)/1.055)**2.4
        return sum(linear(x/255)*k for x,k in zip(rgb,(.2126,.7152,.0722)))
    a,b = sorted(luminance(data[key]) for key in ("foreground","background"))
    return round((b+.05)/(a+.05),3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--input", type=Path)
    group.add_argument("--selftest", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        data = {"foreground":"#ffffff","background":"#000000"} if args.selftest else read_data(args.input)
        result = calculate(data)
        if args.selftest and result != 21:
            raise ValueError("Unexpected result")
        print(json.dumps(dict(status="ok", result=result)))
    except (ValueError, TypeError, KeyError, OSError, RuntimeError, OverflowError) as error:
        print(json.dumps(dict(status="fail", error=str(error))))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
