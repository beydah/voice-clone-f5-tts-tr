"""Calculate final duration for sequential cuts before transitions."""
import argparse
import json
from pathlib import Path


def calculate(data):
    if any(row["start"] < 0 or row["end"] <= row["start"] for row in data):
        raise ValueError("Each cut needs a positive duration")
    return round(sum(row["end"]-row["start"] for row in data), 6)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--input", type=Path)
    group.add_argument("--selftest", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        data = [{"start":1,"end":4},{"start":2,"end":6}] if args.selftest else json.loads(args.input.read_text(encoding="utf-8"))
        result = calculate(data)
        if args.selftest and result != 7:
            raise ValueError("Unexpected result")
        print(json.dumps(dict(status="ok", result=result)))
    except (ValueError, TypeError, KeyError, OSError, OverflowError) as error:
        print(json.dumps(dict(status="fail", error=str(error))))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
