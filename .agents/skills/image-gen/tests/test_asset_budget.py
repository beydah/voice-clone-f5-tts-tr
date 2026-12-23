import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(script, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / script), *args], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout)


def test_selftest():
    code, out = run("asset_budget.py", "--selftest")
    assert code == 0 and out["status"] == "ok"


def test_lists_over_budget(tmp_path):
    f = tmp_path / "in.json"
    f.write_text('{"limit":100,"bytes":{"a":50,"b":150,"c":200}}', encoding="utf-8")
    code, out = run("asset_budget.py", "--input", str(f), "--json")
    assert code == 0 and out["status"] == "ok" and sorted(out["result"]) == ["b", "c"]


def test_missing_file_fails(tmp_path):
    code, out = run("asset_budget.py", "--input", str(tmp_path / "none.json"), "--json")
    assert code == 1 and out["status"] == "fail"


def image(path, size=(108, 135), mode="RGB", color=(20, 40, 90), box=None):
    Image = pytest.importorskip("PIL.Image")
    im = Image.new(mode, size, color)
    if box:
        im.paste((200, 60, 40, 255) if mode == "RGBA" else (200, 60, 40), box)
    im.save(path)
    return str(path)


def test_files_are_measured_not_declared(tmp_path):
    good = image(tmp_path / "good.png", box=(20, 20, 80, 90))
    wrong = image(tmp_path / "wrong.png", size=(100, 100), box=(20, 20, 80, 90))
    code, out = run("asset_budget.py", "--files", good, wrong, str(tmp_path / "none.png"), "--expect-size", "108x135", "--json")
    rows = {Path(r["path"]).name: r["problems"] for r in out["files"]}
    assert code == 1 and out["status"] == "fail" and rows["good.png"] == []
    assert "expected 108x135" in rows["wrong.png"][0] and "missing" in rows["none.png"][0]


def test_fake_transparency_is_caught(tmp_path):
    cut = image(tmp_path / "cut.png", mode="RGBA", color=(0, 0, 0, 0), box=(20, 20, 80, 90))
    fake = image(tmp_path / "fake.png", mode="RGBA", color=(255, 255, 255, 255))
    touching = image(tmp_path / "touch.png", mode="RGBA", color=(0, 0, 0, 0), box=(0, 20, 80, 90))
    code, out = run("asset_budget.py", "--files", cut, fake, touching, "--require-alpha", "--json")
    p = {Path(r["path"]).name: " ".join(r["problems"]) for r in out["files"]}
    assert code == 1 and p["cut.png"] == "" and "opaque" in p["fake.png"] and "edge" in p["touch.png"]


def test_weight_limit_and_sheet(tmp_path):
    f = image(tmp_path / "a.png", box=(20, 20, 80, 90))
    sheet = tmp_path / "sheet.png"
    code, out = run("asset_budget.py", "--files", f, f, "--limit-kb", "500", "--sheet", str(sheet), "--json")
    assert code == 0 and out["sheet"] == str(sheet) and sheet.stat().st_size > 500
    code, out = run("asset_budget.py", "--files", f, "--limit-kb", "0.01", "--json")
    assert code == 1 and "KB" in out["files"][0]["problems"][0]
