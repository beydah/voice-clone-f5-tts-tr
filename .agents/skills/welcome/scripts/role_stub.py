#!/usr/bin/env python3
"""Create the five-file role skeleton under `.agents/roles/<NN_role-name>/`.

Files: AGENT.md (Markdown) plus RULES.toon, KNOWLEDGE.toon, MEMORY.toon, TASKS.toon (TOON),
rendered from ../templates/role-*.{md,toon} when present. Dry-run by default; --write
creates only files that do not exist yet (existing role docs are never
overwritten).
"""
import argparse
import datetime
import json
import os
import re
import sys
import tempfile

FILES = {"AGENT.md": "role-agent.md", "RULES.toon": "role-rules.toon", "TASKS.toon": "role-tasks.toon",
         "KNOWLEDGE.toon": "role-knowledge.toon", "MEMORY.toon": "role-memory.toon"}
FALLBACK = {"AGENT.md": "# {{ROLE}}\n\n## Mission\n\n",
            "RULES.toon": "role: {{ROLE}}\nfile: rules\nrules: []\n",
            "TASKS.toon": "role: {{ROLE}}\nfile: tasks\nstatuses[4]: open,doing,done,dropped\ntasks: []\n",
            "KNOWLEDGE.toon": "role: {{ROLE}}\nfile: knowledge\nfacts: []\n",
            "MEMORY.toon": "role: {{ROLE}}\nfile: memory\nentries: []\n"}


def add_args(p):
    p.add_argument("--root", default=".", help="repository root")
    p.add_argument("--role", default="01_role-name", help="folder name, NN_kebab-case")
    p.add_argument("--write", action="store_true", help="create the files")


def content(name, role):
    tpl = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "templates",
                       FILES.get(name, ""))
    if name in FILES and os.path.isfile(tpl):
        with open(tpl, encoding="utf-8") as fh:
            text = fh.read()
    else:
        text = FALLBACK[name]
    return text.replace("{{ROLE}}", role).replace("{{DATE}}", datetime.date.today().isoformat())


def run(a):
    if not re.fullmatch(r"\d{2}_[a-z0-9][a-z0-9-]*", a.role):
        return {"status": "fail", "error": "role must look like 01_product-manager"}
    folder = os.path.join(a.root, ".agents", "roles", a.role)
    todo = [n for n in FALLBACK if not os.path.exists(os.path.join(folder, n))]
    if a.write:
        os.makedirs(folder, exist_ok=True)
        for name in todo:
            with open(os.path.join(folder, name), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(content(name, a.role))
    return {"status": "ok" if todo else "warn", "folder": folder, "to_create": todo,
            "written": bool(a.write)}


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        bad = run(argparse.Namespace(root=tmp, role="Bad Name", write=True))
        good = run(argparse.Namespace(root=tmp, role="01_dev", write=True))
        again = run(argparse.Namespace(root=tmp, role="01_dev", write=True))
        count = len(os.listdir(os.path.join(tmp, ".agents", "roles", "01_dev")))
    okay = bad["status"] == "fail" and good["status"] == "ok" and count == 5 \
        and again["status"] == "warn"
    return {"status": "ok" if okay else "fail", "check": "validate, create 5, no overwrite"}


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
