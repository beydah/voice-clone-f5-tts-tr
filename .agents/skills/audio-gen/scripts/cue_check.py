"""Find effects outside the clip."""
import argparse
import json
from pathlib import Path


def calculate(data):
    return [i for i, cue in enumerate(data["sfx"])
            if cue["t"] < 0 or cue.get("len", 0) < 0 or
            cue["t"] + cue.get("len", 0) > data["duration"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--input", type=Path)
    group.add_argument("--selftest", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        data = {"duration":5,"sfx":[{"t":4,"len":2}]} if args.selftest else json.loads(args.input.read_text(encoding="utf-8"))
        result = calculate(data)
        if args.selftest and result != [0]:
            raise ValueError("Unexpected result")
        print(json.dumps(dict(status="ok", result=result)))
    except (ValueError, TypeError, KeyError, OSError, OverflowError) as error:
        print(json.dumps(dict(status="fail", error=str(error))))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
