#!/usr/bin/env python3
"""Build a self-contained sub-agent brief (Stage 7) from structured inputs.

Produces Markdown with goal, owned scope, a DO-NOT-touch block, model tier,
done criterion and the verification command the manager will run. Prints the
brief inside the JSON result; --write FILE also saves it.
"""
import argparse
import json
import os
import sys
import tempfile


def add_args(p):
    p.add_argument("--goal", default="")
    p.add_argument("--scope", action="append", default=[], help="owned path (repeatable)")
    p.add_argument("--forbid", action="append", default=[], help="forbidden path (repeatable)")
    p.add_argument("--model", default="haiku", help="model tier (cheapest adequate)")
    p.add_argument("--done", default="", help="done criterion")
    p.add_argument("--verify", default="", help="command the manager will run")
    p.add_argument("--write", metavar="FILE", help="save the brief to FILE")


def build(a):
    scope = "\n".join(f"- `{s}`" for s in a.scope) or "- (none given)"
    forbid = "\n".join(f"- `{s}`" for s in a.forbid) or "- everything outside the scope above"
    return (f"# Sub-agent brief\n\n**Model tier:** {a.model}\n\n## Goal\n{a.goal}\n\n"
            f"## You own these paths\n{scope}\n\n"
            f"## DO NOT touch these paths (another agent runs in parallel)\n{forbid}\n\n"
            f"## Done when\n{a.done}\n\n## Manager verifies with\n`{a.verify}`\n\n"
            "## Report format\nChanged files, command output, anything unverified. "
            "No secrets in the report.\n")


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
        out = os.path.join(tmp, "b.md")
        res = run(argparse.Namespace(goal="g", scope=["src/a"], forbid=["src/b"], model="haiku",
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
