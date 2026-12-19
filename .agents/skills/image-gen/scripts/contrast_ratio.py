"""Compute relative luminance contrast between two sRGB hex colors."""
import argparse
import json
from pathlib import Path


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
        data = {"foreground":"#ffffff","background":"#000000"} if args.selftest else json.loads(args.input.read_text(encoding="utf-8"))
        result = calculate(data)
        if args.selftest and result != 21:
            raise ValueError("Unexpected result")
        print(json.dumps(dict(status="ok", result=result)))
    except (ValueError, TypeError, KeyError, OSError, OverflowError) as error:
        print(json.dumps(dict(status="fail", error=str(error))))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
