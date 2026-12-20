"""Estimate worst case summed peak for simultaneous dBFS inputs."""
import argparse
import json
import math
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
    """Read a .toon (preferred) or .json input file."""
    text = open(path, encoding="utf-8").read()
    return _toon().loads(text) if str(path).endswith(".toon") else json.loads(text)


def calculate(data):
    peak = sum(10**(db/20) for db in data["peaks_db"])
    if peak <= 0:
        raise ValueError("Provide at least one peak")
    return round(20*math.log10(peak), 2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--input", type=Path)
    group.add_argument("--selftest", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        data = {"peaks_db":[0,0]} if args.selftest else read_data(args.input)
        result = calculate(data)
        if args.selftest and result != 6.02:
            raise ValueError("Unexpected result")
        print(json.dumps(dict(status="ok", result=result)))
    except (ArithmeticError, ValueError, TypeError, KeyError, OSError, OverflowError) as error:
        print(json.dumps(dict(status="fail", error=str(error))))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
