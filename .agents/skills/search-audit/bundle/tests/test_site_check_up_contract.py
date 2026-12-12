"""site-check-up skill sozlesmesi: frontmatter, kok/global kopya esitligi, rapor basligi."""
import hashlib
import re
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.static

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / ".agents/skills/site-check-up"
GLOBAL = Path.home() / ".agents/skills/site-check-up"
TOOLS = ["site_page_select", "site_visual_audit", "site_spell_check", "site_findings_merge", "site_checkup_report"]


def md5(p):
    return hashlib.md5(p.read_bytes()).hexdigest()


def test_frontmatter():
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert text.startswith("---\nname: site-check-up\ndescription: ")


@pytest.mark.skipif(not GLOBAL.exists(), reason="global kopya yok")
def test_global_copy_identical():
    assert md5(SKILL / "SKILL.md") == md5(GLOBAL / "SKILL.md")
    for t in TOOLS:
        assert md5(ROOT / f".agents/tools/{t}.py") == md5(GLOBAL / f"bundle/tools/{t}.py"), t
        assert md5(ROOT / f".agents/tests/test_{t}.py") == md5(GLOBAL / f"bundle/tests/test_{t}.py"), t


def test_report_title_and_sections(tmp_path):
    sys.path.insert(0, str(ROOT / ".agents/tools"))
    import json, subprocess
    f = {"status": "ok", "date": "2026-10-14", "sites": {
        s: {"base": f"https://{s}.test", "pages_checked": 1, "distribution": {"ana": 1}, "metrics": {},
            "findings": [], "actions": [], "counts": {"KRITIK": 0, "YUKSEK": 0, "ORTA": 0}} for s in ("alfa", "beta")}}
    fp = tmp_path / "findings.json"
    fp.write_text(json.dumps(f), encoding="utf-8")
    out = tmp_path / "r.html"
    subprocess.run([sys.executable, str(ROOT / ".agents/tools/site_checkup_report.py"), "--findings", str(fp),
                    "--out", str(out), "--json"], check=True, capture_output=True)
    html = out.read_text(encoding="utf-8")
    m = re.search(r"<title>(.*?)</title>", html)
    assert m and re.fullmatch(r"ilkay/site-check-up/\d{6}", m.group(1))
    assert "Geist" in html and "#f9fafb" in html
    assert "alfa" in html and "beta" in html
    assert len(html.encode()) < 16 * 1024 * 1024
