"""Calculate a centered crop rectangle for a target aspect ratio."""
import argparse
import json
from pathlib import Path


def calculate(data):
    w,h,r = data["width"],data["height"],data["ratio"]
    if min(w,h,r) <= 0:
        raise ValueError("Dimensions and ratio must be positive")
    cw,ch = min(w,round(h*r)),min(h,round(w/r))
    return [(w-cw)//2,(h-ch)//2,cw,ch]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--input", type=Path)
    group.add_argument("--selftest", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        data = {"width":1200,"height":1000,"ratio":0.8} if args.selftest else json.loads(args.input.read_text(encoding="utf-8"))
        result = calculate(data)
        if args.selftest and result != [200,0,800,1000]:
            raise ValueError("Unexpected result")
        print(json.dumps(dict(status="ok", result=result)))
    except (ValueError, TypeError, KeyError, OSError, OverflowError) as error:
        print(json.dumps(dict(status="fail", error=str(error))))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
