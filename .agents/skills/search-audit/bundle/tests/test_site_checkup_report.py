"""site_checkup_report: slayt destesi, kacis, gorsel gomme, boyut butcesi (ag yok)."""
import json
import random
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import site_checkup_report as scr  # noqa: E402

pytestmark = pytest.mark.static
Image = pytest.importorskip("PIL.Image")


def noisy_jpg(path, size=(500, 350)):
    path.parent.mkdir(parents=True, exist_ok=True)
    rnd = random.Random(1)
    im = Image.new("RGB", size)
    im.putdata([(rnd.randrange(256), rnd.randrange(256), rnd.randrange(256)) for _ in range(size[0] * size[1])])
    im.save(path, "JPEG", quality=90)


def finding(i, sev, ev, title="Mobilde yana kayma var", msg="div.slider taşıyor", urls=None):
    urls = urls or [f"https://alfa.test/p{i}"]
    return {"id": f"alfa-{i:02d}", "sev": sev, "category": "tasarim", "type": "kayma-mobil", "title": title, "msg": msg,
            "urls": urls, "count": len(urls), "evidence": ev, "detail": ["div.slider"]}


@pytest.fixture
def fx(tmp_path):
    for n in ("a.jpg", "b-mobil.jpg", "c.jpg"):
        noisy_jpg(tmp_path / "shots" / n)
    alfa = [finding(1, "KRITIK", ["shots/a.jpg"]),
            finding(2, "YUKSEK", ["shots/b-mobil.jpg"]),
            {**finding(3, "ORTA", [], title="Tarayıcı konsolunda hata var", msg="<script>alert(1)</script>"), "category": "console", "type": "console"}]
    alfa[2]["id"] = "alfa-03"
    data = {"status": "ok", "date": "2026-10-14", "dir": str(tmp_path), "blocked_reason": None, "totals": {
        "KRITIK": 1, "YUKSEK": 1, "ORTA": 1, "pages_checked": 7, "findings": 3, "sites": 2}, "sites": {
        "alfa": {"base": "https://alfa.test", "pages_checked": 5, "distribution": {"okul": 3, "blog": 2},
                 "metrics": {"pages_checked": 5, "lcp_p75_ms": 3100, "lcp_poor_pages": 1, "cls_max": 0.3, "cls_poor_pages": 1,
                             "ttfb_p75_ms": 400, "avg_weight_kb": 800.5, "console_error_pages": 1, "pages_with_issues": 2},
                 "findings": alfa, "counts": {"KRITIK": 1, "YUKSEK": 1, "ORTA": 1},
                 "actions": [{"priority": "Kritik", "what": "Mobilde yana kaymaya yol açan div.slider genişliğini %100 ile sınırla",
                              "where": "https://alfa.test/p1", "who": "Tasarım", "finding_ids": ["alfa-01"]}]},
        "beta": {"base": "https://beta.test", "pages_checked": 2, "distribution": {"okul": 2},
                 "metrics": {"pages_checked": 2, "lcp_p75_ms": 1200, "lcp_poor_pages": 0, "cls_max": 0.0, "cls_poor_pages": 0,
                             "ttfb_p75_ms": 100, "avg_weight_kb": 300, "console_error_pages": 0, "pages_with_issues": 0},
                 "findings": [], "counts": {"KRITIK": 0, "YUKSEK": 0, "ORTA": 0},
                 "actions": [{"priority": "Bilgi", "what": "Sorun bulunmadı — ölçümleri izlemeye devam et", "where": "", "who": "Yazılımcı", "finding_ids": []}]}}}
    f = tmp_path / "findings.json"
    f.write_text(json.dumps(data), encoding="utf-8")
    return tmp_path, f


def run(f, out, *extra):
    import io
    import contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = scr.main(["--findings", str(f), "--out", str(out), "--json", *extra])
    assert rc == 0
    return json.loads(buf.getvalue())


def test_title_and_tokens(fx):
    d, f = fx
    res = run(f, d / "r.html")
    h = (d / "r.html").read_text(encoding="utf-8")
    t = re.search(r"<title>(.*?)</title>", h).group(1)
    assert t == "ilkay/site-check-up/261014" and re.match(r"^ilkay/site-check-up/\d{6}$", t)
    assert "fonts.googleapis.com/css2?family=Geist" in h and "--bg:#f9fafb" in h
    assert res["status"] == "ok" and res["slides"] == 2 + 2 * 2 + 2  # kapak, genel, site x2, yontem, oncelik


def test_custom_title(fx):
    d, f = fx
    run(f, d / "r.html", "--title", "ilkay/site-check-up/990101")
    assert "<title>ilkay/site-check-up/990101</title>" in (d / "r.html").read_text(encoding="utf-8")


def test_site_sections_and_images(fx):
    d, f = fx
    res = run(f, d / "r.html")
    h = (d / "r.html").read_text(encoding="utf-8")
    for site in ("alfa", "beta"):
        assert f'data-title="{site} · ölçümler"' in h and f'data-title="{site} · aksiyonlar"' in h
    assert "Mobilde yana kayma var" in h and "Aksiyon maddeleri" in h and "LCP p75" in h
    assert "Sorun bulunmadı" in h  # sifir bulgulu site
    assert h.count("data:image/jpeg;base64,") == res["images_embedded"] == 2 and res["images_dropped"] == 0


def test_html_escaped(fx):
    d, f = fx
    run(f, d / "r.html")
    h = (d / "r.html").read_text(encoding="utf-8")
    assert "<script>alert(1)</script>" not in h and "&lt;script&gt;alert(1)&lt;/script&gt;" in h


def test_size_budget_drops_images(fx):
    d, f = fx
    big = run(f, d / "big.html")
    res = run(f, d / "small.html", "--max-mb", "0.03")
    assert res["status"] == "ok" and res["images_dropped"] >= 1
    assert res["bytes"] < big["bytes"]
    assert "Boyut sınırı" in (d / "small.html").read_text(encoding="utf-8")


def test_missing_findings_file(tmp_path, capsys):
    assert scr.main(["--findings", str(tmp_path / "yok.json"), "--out", str(tmp_path / "o.html"), "--json"]) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "error"
