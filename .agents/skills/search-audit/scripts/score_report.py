#!/usr/bin/env python3
"""Compute SEO / GEO / AEO scores from a findings.json file.

Each area starts at 100 and loses points per finding by severity (critical 25,
high 15, medium 7, low 3, floor 0). The overall score is the mean of the three
areas. Status: ok when every area >= 80, warn when any is below 80, fail when
any is below 50. Read-only unless --write is given, which stores the computed
scores back into the file's "scores" object.

Usage:
  python score_report.py --findings findings.json --json
  python score_report.py --findings findings.json --write --json
  python score_report.py --selftest --json
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

PENALTY = {"critical": 25, "high": 15, "medium": 7, "low": 3}
AREAS = ("seo", "geo", "aeo")


def score(data):
    scores = {a: 100 for a in AREAS}
    counts = {a: {k: 0 for k in PENALTY} for a in AREAS}
    unknown = []
    for f in data.get("findings", []):
        area = str(f.get("area", "")).lower()
        sev = str(f.get("severity", "")).lower()
        if area not in AREAS or sev not in PENALTY:
            unknown.append(f.get("id", "?"))
            continue
        counts[area][sev] += 1
        scores[area] = max(0, scores[area] - PENALTY[sev])
    overall = round(sum(scores.values()) / len(AREAS))
    low = min(scores.values())
    status = "fail" if low < 50 else ("warn" if low < 80 else "ok")
    return {"status": status, "scores": {**scores, "overall": overall},
            "finding_counts": counts, "unrecognized_findings": unknown}


def selftest():
    data = {"findings": [
        {"id": "a", "area": "seo", "severity": "high"},
        {"id": "b", "area": "seo", "severity": "low"},
        {"id": "c", "area": "geo", "severity": "critical"},
        {"id": "d", "area": "xyz", "severity": "low"},
    ]}
    res = score(data)
    assert res["scores"]["seo"] == 82 and res["scores"]["geo"] == 75 and res["scores"]["aeo"] == 100, res
    assert res["status"] == "warn" and res["unrecognized_findings"] == ["d"]
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "findings.json"
        f.write_text(json.dumps(data), encoding="utf-8")
        loaded = json.loads(f.read_text(encoding="utf-8"))
        loaded["scores"] = score(loaded)["scores"]
        f.write_text(json.dumps(loaded), encoding="utf-8")
        assert json.loads(f.read_text(encoding="utf-8"))["scores"]["overall"] == 86
    return {"status": "ok", "selftest": "score_report"}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--findings", help="path to findings.json")
    p.add_argument("--write", action="store_true", help="store computed scores in the file")
    p.add_argument("--json", action="store_true")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args(argv)
    if a.selftest:
        result = selftest()
    elif not a.findings or not Path(a.findings).is_file():
        result = {"status": "fail", "error": "--findings missing or not found"}
    else:
        try:
            path = Path(a.findings)
            data = json.loads(path.read_text(encoding="utf-8"))
            result = score(data)
            if a.write:
                data["scores"] = result["scores"]
                path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                result["written"] = str(path)
        except ValueError as e:
            result = {"status": "fail", "error": f"invalid JSON: {e}"}
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
