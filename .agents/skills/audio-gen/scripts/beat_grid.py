"""Calculate beat timestamps for a clip."""
import argparse
import json
import math
from pathlib import Path


def calculate(data):
    bpm, duration = data["bpm"], data["duration"]
    if not (0 < bpm <= 500 and 0 < duration <= 3600):
        raise ValueError("Invalid tempo or duration")
    return [round(i*60/bpm, 5) for i in range(math.ceil(duration*bpm/60))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--input", type=Path)
    group.add_argument("--selftest", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        data = {"bpm":120,"duration":2} if args.selftest else json.loads(args.input.read_text(encoding="utf-8"))
        result = calculate(data)
        if args.selftest and result != [0,0.5,1,1.5]:
            raise ValueError("Unexpected result")
        print(json.dumps(dict(status="ok", result=result)))
    except (ValueError, TypeError, KeyError, OSError, OverflowError) as error:
        print(json.dumps(dict(status="fail", error=str(error))))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
