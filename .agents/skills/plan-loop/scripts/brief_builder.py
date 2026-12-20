#!/usr/bin/env python3
"""Build a self-contained sub-agent brief (Stage 6) from structured inputs.

Produces TOON with goal, owned scope, a DO-NOT-touch block, model tier,
done criterion and the verification command the manager will run. Prints the
brief inside the JSON result; --write FILE also saves it.
"""
import argparse
import sys
from pathlib import Path

import json
import os
import tempfile


# A synced skill set shares the same audited TOON implementation.
def toon_codec():
    here = Path(__file__).resolve().parent
    for folder in (here, here.parents[1] / "welcome" / "scripts", *(p / "tools" for p in here.parents)):
        if (folder / "_toon.py").is_file():
            sys.path.insert(0, str(folder))
            try:
                import _toon
                return _toon
            finally:
                sys.path.pop(0)
    raise RuntimeError("TOON codec not found: install the welcome skill next to this one.")


RULES = ["Do this work yourself. Do not start sub-agents.",
         "Do not commit. Do not use git stash / checkout / reset / clean.",
         "DO NOT touch paths outside scope.",
         "Report anything without evidence as left open."]


def add_args(p):
    p.add_argument("--goal", default="")
    p.add_argument("--scope", action="append", default=[], help="owned path (repeatable)")
    p.add_argument("--forbid", action="append", default=[], help="forbidden path (repeatable)")
    p.add_argument("--agent", default="a1", help="agent label")
    p.add_argument("--model", "--tier", dest="model", default="cheap",
                   help="model tier: cheap / mid / strong (cheapest adequate)")
    p.add_argument("--item", action="append", default=[], help="numbered work item (repeatable)")
    p.add_argument("--done", default="", help="done criterion")
    p.add_argument("--verify", default="", help="command the manager will run")
    p.add_argument("--write", metavar="FILE", help="save the brief to FILE")


def build(a):
    return toon_codec().dumps(dict(agent=getattr(a, "agent", "a1"), tier=a.model, goal=a.goal,
        scope=a.scope, forbid=a.forbid, work_items=list(getattr(a, "item", []) or []),
        rules=RULES, done=a.done, verify=a.verify,
        report="Changed files, checks run, what was left open. No secrets."))


def run(a):
    missing = [n for n, v in (("goal", a.goal), ("scope", a.scope), ("done", a.done),
                              ("verify", a.verify)) if not v]
    brief = build(a)
    if a.write:
        with open(a.write, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(brief)
    return {"status": "warn" if missing else "ok", "missing": missing, "brief": brief}


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "b.toon")
        res = run(argparse.Namespace(goal="g", scope=["src/a"], forbid=["src/b"], model="cheap",
                                     done="d", verify="pytest", write=out))
        okay = res["status"] == "ok" and os.path.isfile(out) and "DO NOT touch" in res["brief"]
        partial = run(argparse.Namespace(goal="", scope=[], forbid=[], model="m", done="",
                                         verify="", write=None))
    return {"status": "ok" if okay and partial["status"] == "warn" else "fail",
            "check": "complete brief ok, incomplete warns"}


def _emit(res, as_json):
    if as_json:
        print(json.dumps(res, indent=2, ensure_ascii=True))
    else:
        for key, val in res.items():
            print(f"{key}: {val}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--json", action="store_true", help="emit JSON")
    parser.add_argument("--selftest", action="store_true",
                        help="run an offline self-check in a temp dir")
    add_args(parser)
    args = parser.parse_args(argv)
    res = selftest() if args.selftest else run(args)
    _emit(res, args.json or args.selftest)
    return 1 if res.get("status") == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
