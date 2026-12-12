#!/usr/bin/env python3
"""Bootstrap the `.agents/` surface and, optionally, a role skeleton (welcome, first-time path).

Folders: reports which of roles/, skills/, tools/, tests/, flows/ exist under <root>/.agents;
--write creates the missing ones (with a .gitkeep) and never touches existing content.
Role (--role NN_kebab-name): the five role files AGENT.md, RULES.toon, KNOWLEDGE.toon,
MEMORY.toon, TASKS.toon rendered from ../templates/role-skeleton.txt; --write creates only the
files that do not exist yet (existing role docs are never overwritten). Dry-run by default.
"""
import argparse
import datetime
import json
import os
import re
import sys
import tempfile

FOLDERS = ["roles", "skills", "tools", "tests", "flows"]
ROLE_FILES = ["AGENT.md", "RULES.toon", "KNOWLEDGE.toon", "MEMORY.toon", "TASKS.toon"]
TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "templates", "role-skeleton.txt")
FALLBACK = {"AGENT.md": "# {{ROLE}}\n\n## Mission\n\n",
            "RULES.toon": "role: {{ROLE}}\nfile: rules\nrules: []\n",
            "TASKS.toon": "role: {{ROLE}}\nfile: tasks\nstatuses[4]: open,doing,done,dropped\ntasks: []\n",
            "KNOWLEDGE.toon": "role: {{ROLE}}\nfile: knowledge\nfacts: []\n",
            "MEMORY.toon": "role: {{ROLE}}\nfile: memory\nentries: []\n"}


def add_args(p):
    p.add_argument("--root", default=".", help="repository root")
    p.add_argument("--role", help="also create a role skeleton, folder name NN_kebab-case")
    p.add_argument("--write", action="store_true", help="create missing folders / files")


def role_templates(path=TEMPLATE):
    out = dict(FALLBACK)
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            chunks = re.split(r"^=== (\S+) ===\n", fh.read(), flags=re.M)
        for name, body in zip(chunks[1::2], chunks[2::2]):
            if name in out:
                out[name] = body
    return out


def bootstrap_folders(root, write):
    base = os.path.join(root, ".agents")
    missing = [f for f in FOLDERS if not os.path.isdir(os.path.join(base, f))]
    created = []
    if write:
        for name in missing:
            path = os.path.join(base, name)
            os.makedirs(path, exist_ok=True)
            with open(os.path.join(path, ".gitkeep"), "w", encoding="utf-8"):
                pass
            created.append(name)
    return {"status": "ok" if (not missing or write) else "warn", "missing": [] if write else missing, "created": created}


def stub_role(root, role, write):
    if not re.fullmatch(r"\d{2}_[a-z0-9][a-z0-9-]*", role):
        return {"status": "fail", "error": "role must look like 01_product-manager"}
    folder = os.path.join(root, ".agents", "roles", role)
    todo = [n for n in ROLE_FILES if not os.path.exists(os.path.join(folder, n))]
    if write and todo:
        tpl = role_templates()
        os.makedirs(folder, exist_ok=True)
        for name in todo:
            text = tpl[name].replace("{{ROLE}}", role).replace("{{DATE}}", datetime.date.today().isoformat())
            with open(os.path.join(folder, name), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
    return {"status": "ok" if todo else "warn", "folder": folder, "to_create": todo, "written": bool(write)}


def run(a):
    res = bootstrap_folders(a.root, a.write)
    if getattr(a, "role", None):
        role = stub_role(a.root, a.role, a.write)
        res["role"] = role
        if role["status"] == "fail":
            res["status"] = "fail"
    return res


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        dry = run(argparse.Namespace(root=tmp, role=None, write=False))
        done = run(argparse.Namespace(root=tmp, role=None, write=True))
        again = run(argparse.Namespace(root=tmp, role=None, write=False))
        bad = run(argparse.Namespace(root=tmp, role="Bad Name", write=True))
        good = run(argparse.Namespace(root=tmp, role="01_dev", write=True))
        rerun = run(argparse.Namespace(root=tmp, role="01_dev", write=True))
        folder = os.path.join(tmp, ".agents", "roles", "01_dev")
        count = len(os.listdir(folder))
        with open(os.path.join(folder, "RULES.toon"), encoding="utf-8") as fh:
            rules = fh.read()
    okay = (dry["status"] == "warn" and len(done["created"]) == 5 and again["status"] == "ok"
            and bad["status"] == "fail" and good["role"]["status"] == "ok" and count == 5
            and rerun["role"]["status"] == "warn" and "{{" not in rules and "rules[" in rules)
    return {"status": "ok" if okay else "fail", "check": "folders dry/create/idempotent, role validate/create 5/no overwrite"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--json", action="store_true", help="emit JSON")
    parser.add_argument("--selftest", action="store_true", help="run an offline self-check in a temp dir")
    add_args(parser)
    args = parser.parse_args(argv)
    res = selftest() if args.selftest else run(args)
    print(json.dumps(res, indent=2, ensure_ascii=True) if (args.json or args.selftest) else
          "\n".join(f"{k}: {v}" for k, v in res.items()))
    return 1 if res.get("status") == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
