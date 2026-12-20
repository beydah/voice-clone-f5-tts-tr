"""Tests for scripts/_toon.py (vendored kit codec)."""
import importlib.util
import json
import os
import subprocess
import sys

import pytest

pytestmark = pytest.mark.static
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def cli(name, *args, cwd=None):
    out = subprocess.run([sys.executable, os.path.join(SCRIPTS, name + ".py"), *args],
                         capture_output=True, text=True, cwd=cwd)
    return out.returncode, out.stdout


def git_repo(path):
    subprocess.run(["git", "init", "-q", str(path)], check=True)

KIT_TOON = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "tools", "_toon.py")


def test_selftest():
    out = subprocess.run([sys.executable, os.path.join(SCRIPTS, "_toon.py")], capture_output=True, text=True)
    assert out.returncode == 0


def test_round_trip_table():
    T = load("_toon")
    data = {"tasks": [{"what": "ship, docs", "evidence": "a.py:2"}], "n": 3}
    assert T.loads(T.dumps(data)) == data


def test_skill_toon_files_parse():
    T = load("_toon")
    root = os.path.dirname(HERE)
    for d in ("references", "templates"):
        names = os.listdir(os.path.join(root, d))
        assert len(names) == 5 and all(n.endswith(".toon") for n in names)
        for n in names:
            with open(os.path.join(root, d, n), encoding="utf-8") as fh:
                T.loads(fh.read())


def test_identical_to_kit_codec():
    if not os.path.isfile(KIT_TOON):
        pytest.skip("not inside the kit")
    with open(KIT_TOON, "rb") as a, open(os.path.join(SCRIPTS, "_toon.py"), "rb") as b:
        assert a.read() == b.read()


def test_rejects_bad_length():
    T = load("_toon")
    with pytest.raises(T.ToonError):
        T.loads("rows[2]{a}:\n  1\n")
