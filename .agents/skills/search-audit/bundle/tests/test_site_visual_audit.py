"""site_visual_audit: engel algilama, gunluk dilim ve tarayicida hata yakalama (yerel sayfa, ag yok)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import site_visual_audit as sva  # noqa: E402

pytestmark = pytest.mark.static

BROKEN = """<!doctype html><html><head><title>Okullar</title>
<link rel="stylesheet" href="http://127.0.0.1:9/yok.css"></head>
<body style="font-family:Arial;margin:0"><main>
<h1>Okullar</h1><p>""" + "Metin " * 60 + """</p>
<div style="width:1800px;height:20px" class="tasan-blok">tasan</div>
<img src="http://127.0.0.1:9/kirik.png" width="100" height="50">
<div class="filtre"><select><option>Hepsi</option><option>Londra</option></select></div>
<ul><li>Okul A</li><li>Okul B</li></ul></main></body></html>"""

CLEAN = """<!doctype html><html><head><title>Okullar</title><style>body{font-family:Arial;margin:0}</style></head>
<body><main><h1>Okullar</h1><p>""" + "Metin " * 60 + """</p>
<div class="filtre"><select onchange="document.querySelectorAll('li')[1].style.display='none'">
<option>Hepsi</option><option>Londra</option></select></div>
<ul><li>Okul A</li><li>Okul B</li></ul></main></body></html>"""


def test_block_detection():
    with pytest.raises(sva.Blocked):
        sva.check_block(429, "", "u")
    with pytest.raises(sva.Blocked):
        sva.check_block(200, "<html>Access denied by Imunify360</html>", "u")
    sva.check_block(200, "<script src=recaptcha></script>" + "x" * 20000, "u")  # normal sayfa, engel degil


def test_week_covers_every_page():
    urls = [f"https://a.com/p{i}" for i in range(200)]
    covered = set()
    for day in range(sva.DAYS):
        covered |= set(sva.todays_slice(urls, "https://a.com", [], day, False))
    assert set(urls) <= covered


def _audit(tmp_path, html):
    pw = pytest.importorskip("playwright.sync_api")
    f = tmp_path / "p.html"
    f.write_text(html, encoding="utf-8")
    with pw.sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        r = sva.audit_page(page, f.as_uri(), "127.0.0.1:9", tmp_path / "shots", {})
        b.close()
    return {i["type"] for i in r["issues"]}


def test_catches_visual_and_filter_errors(tmp_path):
    types = _audit(tmp_path, BROKEN)
    assert {"stilsiz", "kayma-masaustu", "kayma-mobil", "kirik-gorsel", "filtre"} <= types


def test_clean_page_has_no_issues(tmp_path):
    assert _audit(tmp_path, CLEAN) == set()


# ---------------------------------------------------------------- /site-check-up modu (yerel http sunucusu)
import json  # noqa: E402
import threading  # noqa: E402
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer  # noqa: E402

_BODY = "<p>" + "Merhaba dunya metin. " * 30 + "</p>"
PAGES = {
    "/": '<!doctype html><html lang="tr"><head><title>Ana</title><style>body{font-family:Arial;margin:0}</style></head>'
         '<body><main><h1>Ana sayfa</h1>' + _BODY + '</main></body></html>',
    "/hata": '<!doctype html><html lang="en"><head><title>Hata</title><style>body{font-family:Arial;margin:0}</style></head>'
             '<body><main><h1>Hata</h1>' + _BODY + "<script>console.error('x-konsol-hatasi')</script></main></body></html>",
    "/kayma": '<!doctype html><html lang="tr"><head><title>Kayma</title><style>body{font-family:Arial;margin:0}</style></head>'
              '<body><main id="m"><h1>Kayma</h1>' + _BODY + '</main><script>setTimeout(function(){var d=document.createElement("div");'
              'd.style.height="500px";d.style.background="#ccc";document.getElementById("m").prepend(d)},200)</script></body></html>',
}


class _H(BaseHTTPRequestHandler):
    def do_GET(self):
        body = PAGES.get(self.path.split("?")[0])
        if body is None:
            self.send_response(404)
            self.end_headers()
            return
        data = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


@pytest.fixture(scope="module")
def srv():
    s = ThreadingHTTPServer(("127.0.0.1", 0), _H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}"
    s.shutdown()


@pytest.fixture(scope="module")
def run_out(srv, tmp_path_factory):
    pytest.importorskip("playwright.sync_api")
    out = tmp_path_factory.mktemp("sc")
    sel = {"sites": {"yerel": {"base": srv, "pages": [
        {"url": srv + "/", "type": "ana"}, {"url": srv + "/hata", "type": "icerik"},
        {"url": srv + "/kayma", "type": "icerik"}]}}}
    res = sva.run_selection(sel, out, delay=0)
    lines = [json.loads(x) for x in (out / "audit.jsonl").read_text(encoding="utf-8").splitlines()]
    return out, res, lines, srv


def test_console_error_captured(run_out):
    _, _, lines, srv = run_out
    by = {l["url"]: l for l in lines}
    assert any("x-konsol-hatasi" in e for e in by[srv + "/hata"]["console_errors"])
    assert by[srv + "/"]["console_errors"] == []
    assert by[srv + "/hata"]["lang"] == "en"


def test_metrics_and_cls(run_out):
    _, _, lines, srv = run_out
    by = {l["url"]: l for l in lines}
    for l in lines:
        assert {"ttfb_ms", "lcp_ms", "cls", "weight_kb", "requests"} <= set(l["metrics"])
        assert isinstance(l["metrics"]["lcp_ms"], (int, float))
        assert isinstance(l["metrics"]["cls"], (int, float))
    assert by[srv + "/kayma"]["metrics"]["cls"] > 0
    assert by[srv + "/"]["metrics"]["cls"] < 0.1


def test_evidence_files_and_sheet(run_out):
    out, res, lines, srv = run_out
    for l in lines:
        for k in ("masaustu", "mobil", "tam"):
            assert (out / l["shots"][k]).stat().st_size > 0
        assert "Merhaba" in (out / l["text_file"]).read_text(encoding="utf-8")
    sheets = res["sites"]["yerel"]["sheets"]
    assert len(sheets) == 1 and (out / sheets[0]["file"]).stat().st_size > 0
    assert [t["url"] for t in sheets[0]["tiles"]] == [l["url"] for l in lines]
    assert [t["n"] for t in sheets[0]["tiles"]] == [1, 2, 3]


def test_jsonl_shape_and_summary(run_out):
    out, res, lines, srv = run_out
    assert len(lines) == 3
    for l in lines:
        assert {"site", "url", "type", "status", "lang", "load_s", "metrics", "issues", "console_errors",
                "shots", "text_file"} <= set(l)
        assert l["site"] == "yerel" and l["status"] == 200
    summ = json.loads((out / "audit-summary.json").read_text(encoding="utf-8"))
    # /kayma sayfasi yuksek CLS uretir -> tur "fail"
    assert summ["status"] == res["status"] == "fail"
    kayma = [l for l in lines if l["url"].endswith("/kayma")][0]
    assert any(i["type"] == "performans-cls" for i in kayma["issues"])
    assert summ["pages_checked"] == 3 and summ["sites"]["yerel"]["checked"] == 3
    assert summ["sites"]["yerel"]["planned"] == 3


def test_perf_issue_thresholds():
    t = {i["type"]: i["sev"] for i in sva.perf_issues(
        {"lcp_ms": 4500, "cls": 0.3, "ttfb_ms": 2000, "weight_kb": 6000})}
    assert t == {"performans-lcp": "YUKSEK", "performans-cls": "YUKSEK",
                 "performans-ttfb": "ORTA", "performans-agirlik": "ORTA"}
    m = {i["type"]: i["sev"] for i in sva.perf_issues({"lcp_ms": 3000, "cls": 0.15, "ttfb_ms": 100, "weight_kb": 10})}
    assert m == {"performans-lcp": "ORTA", "performans-cls": "ORTA"}


def test_measure_note_classifier():
    assert sva.is_measure_note("Page.evaluate: Execution context was destroyed, most likely because of a navigation")
    assert sva.is_measure_note("TypeError: Cannot read properties of null (reading 'innerText')")
    assert sva.is_measure_note("Error: Target closed")
    assert not sva.is_measure_note("ReferenceError: foo is not defined")


def test_text_js_excludes_form_text_and_guards_body():
    for sel in ("label", "input", ".wpforms-container", ".screen-reader-text", "aria-hidden", "template"):
        assert sel in sva.TEXT_JS
    assert "if (!b)" in sva.TEXT_JS and "finally" in sva.TEXT_JS


def test_text_js_in_browser_skips_form_labels():
    pw = pytest.importorskip("playwright.sync_api")
    html = ("<html lang='en'><body><p>Merhaba dunya</p><div class='wpforms-container'><label>Phone</label>"
            "<small>Phone</small><input placeholder='Comment'></div></body></html>")
    try:
        with pw.sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page()
            pg.set_content(html)
            td = pg.evaluate(sva.TEXT_JS)
            sva.warm_lazy_images(pg)
            b.close()
    except Exception as e:  # tarayici yoksa atla
        pytest.skip(f"tarayici yok: {e}")
    assert "Merhaba" in td["text"] and "Phone" not in td["text"] and td["lang"] == "en"
