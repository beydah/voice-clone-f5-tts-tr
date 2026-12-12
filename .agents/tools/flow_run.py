"""Walk a flow (flows/<name>.toon) step by step; optionally execute its safe automatic steps.

Usage:
  python tools/flow_run.py <name> [--var key=value ...] [--json]              # dry run (default)
  python tools/flow_run.py <name> --apply [--from s3] [--to s6] [--var ...] [--json]

Dry run prints every step with its kind and resolved command. `--apply` runs only steps with
`auto: true` (read-only tool/script calls) whose `<placeholders>` are all filled by `--var`;
it stops at the first `approval` step, at a failing command, or at an unfilled placeholder.
`skill`, `manual` and non-auto steps are listed as "agent" work and never executed.
Commands run from the kit root with a 300 s timeout each. JSON `status`: ok / stopped / error.
"""
from __future__ import annotations

import argparse
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _toon  # noqa: E402
from flow_lint import lint_flow  # noqa: E402

PH_RE = re.compile(r"<([A-Za-z][\w.-]*)>")


def resolve(cmd: str, vars_: dict[str, str]) -> tuple[str, list[str]]:
    missing = [m for m in PH_RE.findall(cmd) if m not in vars_]
    return PH_RE.sub(lambda m: vars_.get(m.group(1), m.group(0)), cmd), missing


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("flow")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    ap.add_argument("--var", action="append", default=[], help="key=value for <key> placeholders")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--from", dest="start")
    ap.add_argument("--to", dest="end")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    root = Path(a.root)
    path = root / "flows" / f"{a.flow}.toon"
    if not path.exists():
        res = {"status": "error", "message": f"flow {a.flow!r} not found"}
        print(json.dumps(res) if a.json else res["message"])
        return 1
    names = {p.stem for p in (root / "flows").glob("*.toon")}
    errs = lint_flow(path, root, names)
    if errs:
        res = {"status": "error", "message": "flow fails lint", "errors": errs}
        print(json.dumps(res, ensure_ascii=False) if a.json else "\n".join(errs))
        return 1
    flow = _toon.load(path)
    vars_ = dict(v.split("=", 1) for v in a.var if "=" in v)
    steps = flow["steps"]
    ids = [s["id"] for s in steps]
    lo = ids.index(a.start) if a.start in ids else 0
    hi = ids.index(a.end) + 1 if a.end in ids else len(steps)
    out, status = [], "ok"
    for s in steps[lo:hi]:
        cmd, missing = resolve(s.get("run") or "", vars_)
        item = {"id": s["id"], "kind": s["kind"], "text": s.get("text", ""), "run": cmd, "action": "agent"}
        if s["kind"] == "approval":
            item["action"] = "approval"
            if a.apply:
                out.append(item)
                status = "stopped"
                break
        elif s.get("auto") and cmd:
            item["action"] = "auto"
            if missing:
                item["missing"] = missing
            if a.apply:
                if missing:
                    item["result"] = "missing vars: " + ", ".join(missing)
                    out.append(item)
                    status = "stopped"
                    break
                try:
                    # Split the template first, then fill placeholders per token, so Windows
                    # paths in --var values keep their backslashes.
                    argv = [PH_RE.sub(lambda m: vars_[m.group(1)], tok) for tok in shlex.split(s["run"])]
                    if argv and argv[0] in ("python", "python3", "py"):
                        argv[0] = sys.executable
                    r = subprocess.run(argv, cwd=root, capture_output=True, text=True, timeout=300)
                    item["exit"] = r.returncode
                    item["stdout"] = r.stdout[-4000:]
                    if r.returncode != 0:
                        item["stderr"] = r.stderr[-2000:]
                        out.append(item)
                        status = "stopped"
                        break
                except (OSError, subprocess.TimeoutExpired) as e:
                    item["exit"] = -1
                    item["stderr"] = str(e)
                    out.append(item)
                    status = "stopped"
                    break
        out.append(item)
    res = {"status": status, "flow": flow["name"], "mode": "apply" if a.apply else "dry-run", "steps": out,
           "done": flow.get("done", [])}
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        print(f"{flow['name']} ({res['mode']})")
        for it in out:
            tag = {"auto": "AUTO ", "approval": "GATE ", "agent": "AGENT"}[it["action"]]
            print(f"  {it['id']:<4} {tag} {it['kind']:<8} {it['text'][:70]}")
            if it["run"]:
                print(f"         $ {it['run']}" + (f"  (missing: {', '.join(it['missing'])})" if it.get("missing") else ""))
            if "exit" in it:
                print(f"         exit {it['exit']}")
        print(status)
    return 0 if status != "error" else 1


if __name__ == "__main__":
    sys.exit(main())
