"""site_findings_merge: birlestirme, tekillestirme, yazim suzgeci, aksiyonlar (ag yok)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import site_findings_merge as sfm  # noqa: E402

pytestmark = pytest.mark.static
PIL = pytest.importorskip("PIL.Image")


def jpg(path, size=(400, 300), color=(200, 80, 80)):
    path.parent.mkdir(parents=True, exist_ok=True)
    PIL.new("RGB", size, color).save(path, "JPEG")


def row(site, n, issues=None, console=None, lcp=1000, cls=0.0):
    return {"site": site, "url": f"https://{site}.test/p{n}", "type": "okul", "status": 200, "lang": "tr", "load_s": 1.0,
            "metrics": {"ttfb_ms": 100 * n, "lcp_ms": lcp, "cls": cls, "weight_kb": 100 * n, "requests": 10},
            "issues": issues or [], "console_errors": console or [],
            "shots": {"masaustu": f"shots/{site}-{n}-d.jpg", "mobil": f"shots/{site}-{n}-m.jpg", "tam": ""}, "text_file": ""}


@pytest.fixture
def d(tmp_path):
    kayma = {"sev": "YUKSEK", "type": "kayma-mobil", "msg": "Mobilde yatay kayma", "detail": ["div.slider"]}
    rows = [row("alfa", i, [dict(kayma)] if i <= 3 else [], lcp=[1000, 2000, 3000, 5000][i - 1] if i <= 4 else 1000,
                cls=0.3 if i == 2 else 0.01, console=["TypeError: x is undefined"] if i <= 2 else None) for i in range(1, 5)]
    rows += [row("beta", 1), row("beta", 2)]
    for r in rows:
        for k in ("masaustu", "mobil"):
            jpg(tmp_path / r["shots"][k])
    (tmp_path / "audit.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    (tmp_path / "audit-summary.json").write_text(json.dumps({"status": "ok", "pages_checked": 6, "sites": {
        "alfa": {"checked": 4, "planned": 4}, "beta": {"checked": 2, "planned": 2}}}), encoding="utf-8")
    cands = [
        {"url": "https://alfa.test/p1", "word": "Londra", "context": "x", "lang": "tr", "rule": "sozlukte-yok", "suggestion": ""},
        {"url": "https://alfa.test/p2", "word": "OGRENCI", "context": "x", "lang": "tr", "rule": "turkce-buyuk-harf", "suggestion": "ÖĞRENCİ"},
        {"url": "https://alfa.test/p3", "word": "OGRENCI", "context": "x", "lang": "tr", "rule": "turkce-buyuk-harf", "suggestion": "ÖĞRENCİ"},
        {"url": "https://alfa.test/p3", "word": "kurslar", "context": "x", "lang": "tr", "rule": "sozlukte-yok", "suggestion": "kurslar"},
    ]
    (tmp_path / "spell.json").write_text(json.dumps({"status": "ok", "sites": {"alfa": {"candidates": cands}}}), encoding="utf-8")
    (tmp_path / "design-1.json").write_text(json.dumps({"sites": {"alfa": {
        "findings": [{"url": "https://alfa.test/p4", "viewport": "mobil", "sev": "KRITIK", "msg": "Buton metni okunmuyor",
                      "evidence": "shots/alfa-4-m.jpg"}],
        "spell_verdicts": [{"url": "https://alfa.test/p1", "word": "Londra", "verdict": "ozel-isim", "suggestion": ""},
                           {"url": "https://alfa.test/p3", "word": "kurslar", "verdict": "hata", "suggestion": "kurslar"}]}}}),
        encoding="utf-8")
    (tmp_path / "selection.json").write_text(json.dumps({"date": "2026-10-14", "sites": {
        "alfa": {"base": "https://alfa.test", "pages": [], "distribution": {"okul": 4}},
        "beta": {"base": "https://beta.test", "pages": [], "distribution": {"okul": 2}}}}), encoding="utf-8")
    return tmp_path


def test_same_offender_three_pages_one_finding(d):
    res = sfm.merge(str(d))
    f = [x for x in res["sites"]["alfa"]["findings"] if x["type"] == "kayma-mobil"]
    assert len(f) == 1 and f[0]["count"] == 3 and len(f[0]["urls"]) == 3
    assert all(".jpg" in e and "-m" in e for e in f[0]["evidence"])  # mobil gorsel tercih edildi


def test_every_finding_has_url_and_evidence(d):
    res = sfm.merge(str(d))
    for s in res["sites"].values():
        for f in s["findings"]:
            assert f["urls"]
            if f["category"] != "yazim":
                assert f["evidence"], f


def test_spell_verdicts(d):
    f = sfm.merge(str(d))["sites"]["alfa"]["findings"]
    words = {x.get("word") for x in f if x["category"] == "yazim"}
    assert "Londra" not in words  # ozel-isim dustu
    assert "OGRENCI" in words  # turkce-buyuk-harf kalir
    ogr = [x for x in f if x.get("word") == "OGRENCI"][0]
    assert ogr["count"] == 2 and ogr["sev"] == "YUKSEK"
    assert "kurslar" in words  # hata karari


def test_p75_math():
    assert sfm.percentile([1, 2, 3, 4], .75) == 3.25
    assert sfm.percentile([], .75) is None


def test_metrics(d):
    m = sfm.merge(str(d))["sites"]["alfa"]["metrics"]
    assert m["pages_checked"] == 4
    assert m["lcp_p75_ms"] == 3500.0 and m["lcp_poor_pages"] == 1
    assert m["cls_max"] == 0.3 and m["cls_poor_pages"] == 1
    assert m["console_error_pages"] == 2 and m["pages_with_issues"] == 3
    assert m["avg_weight_kb"] == 250.0


def test_clean_site_gets_info_action(d):
    a = sfm.merge(str(d))["sites"]["beta"]["actions"]
    assert len(a) == 1 and a[0]["priority"] == "Bilgi" and "Sorun bulunmadı" in a[0]["what"]


def test_actions_sorted_and_reference_findings(d):
    s = sfm.merge(str(d))["sites"]["alfa"]
    order = {"Kritik": 0, "Yüksek": 1, "Orta": 2}
    pr = [order[a["priority"]] for a in s["actions"]]
    assert pr == sorted(pr) and pr[0] == 0
    ids = {f["id"] for f in s["findings"]}
    for a in s["actions"]:
        assert a["finding_ids"] and set(a["finding_ids"]) <= ids and a["who"] in ("Yazılımcı", "İçerik", "Tasarım")
    assert any("div.slider" in a["what"] for a in s["actions"])


def test_blocked_propagates(d):
    (d / "audit-summary.json").write_text(json.dumps({"status": "blocked", "blocked_reason": "CAPTCHA", "sites": {}}), encoding="utf-8")
    r = sfm.merge(str(d))
    assert r["status"] == "blocked" and r["blocked_reason"] == "CAPTCHA"


def test_cli_writes_file(d, capsys):
    assert sfm.main(["--dir", str(d), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "ok"
    assert (d / "findings.json").exists()


def test_measure_notes_do_not_become_js_findings():
    rows = [
        {**row("alfa", 1), "measure_notes": ["Page.evaluate: Execution context was destroyed, most likely because of a navigation"]},
        row("alfa", 2, [{"sev": "ORTA", "type": "js-hata", "msg": "1 JavaScript hatası",
                         "detail": ["Page.evaluate: Execution context was destroyed"]}]),
        row("alfa", 3, [{"sev": "ORTA", "type": "js-hata", "msg": "1 JavaScript hatası",
                         "detail": ["TypeError: Cannot read properties of null (reading 'innerText')"]}]),
    ]
    site = sfm.build_site("alfa", rows, {}, {}, [], ".")
    assert "JavaScript" not in json.dumps(site, ensure_ascii=False)


def test_real_js_error_still_reported():
    rows = [row("alfa", 1, [{"sev": "ORTA", "type": "js-hata", "msg": "1 JavaScript hatası",
                             "detail": ["ReferenceError: foo is not defined"]}])]
    site = sfm.build_site("alfa", rows, {}, {}, [], ".")
    assert "JavaScript" in json.dumps(site, ensure_ascii=False)
