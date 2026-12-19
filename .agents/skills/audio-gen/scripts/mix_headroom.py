"""Estimate worst case summed peak for simultaneous dBFS inputs."""
import argparse
import json
import math
from pathlib import Path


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
        data = {"peaks_db":[0,0]} if args.selftest else json.loads(args.input.read_text(encoding="utf-8"))
        result = calculate(data)
        if args.selftest and result != 6.02:
            raise ValueError("Unexpected result")
        print(json.dumps(dict(status="ok", result=result)))
    except (ValueError, TypeError, KeyError, OSError, OverflowError) as error:
        print(json.dumps(dict(status="fail", error=str(error))))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
