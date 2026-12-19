"""Calculate uncompressed PCM payload bytes."""
import argparse
import json
from pathlib import Path


def calculate(data):
    rate, channels, bits = data["sample_rate"], data["channels"], data["bits"]
    if min(rate, channels, data["duration"]) <= 0 or bits not in (8,16,24,32):
        raise ValueError("Invalid PCM parameters")
    return round(rate*data["duration"])*channels*bits//8


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--input", type=Path)
    group.add_argument("--selftest", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        data = {"duration":1,"channels":2,"bits":16,"sample_rate":48000} if args.selftest else json.loads(args.input.read_text(encoding="utf-8"))
        result = calculate(data)
        if args.selftest and result != 192000:
            raise ValueError("Unexpected result")
        print(json.dumps(dict(status="ok", result=result)))
    except (ValueError, TypeError, KeyError, OSError, OverflowError) as error:
        print(json.dumps(dict(status="fail", error=str(error))))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
