#!/usr/bin/env python3
"""Tum urun sitelerini gercek tarayicida (Chromium) gezip gorsel/islevsel hata arar.

Her sayfa masaustu (1366) ve mobil (375) genislikte acilir; su hatalar aranir:
  KRITIK  sayfa acilmiyor (4xx/5xx, zaman asimi, "sayfa bulunamadi"), CSS yuklenmedi
          (sayfa stilsiz), sayfa bos gorunuyor
  YUKSEK  sayfa yana kayiyor (yatay kaydirma; tasan oge secicisiyle), kirik gorsel,
          filtre tepki vermiyor
  ORTA    yakalanmamis JS hatasi, kendi alan adindaki JS/font dosyasi 4xx/5xx
Filtre testi yalniz secim kutusu / onay kutusu / filtre butonu tiklar; metin yazmaz,
POST formlarina (iletisim, teklif) ve e-posta/telefon alani olan formlara dokunmaz.

Kapsam: sitemap'teki tum sayfalar 7 gune bolunur (crc32(url) % 7); her gun ilgili dilim +
her sitenin ana sayfasi + data/site_walk/pages.json'daki sabit sayfalar gezilir. Boylece
her sayfa haftada en az bir kez kontrol edilir. --all tum sayfalari gezer.

Guvenlik (01_product-manager RULES.md "Canli sunucu guvenlik duvari"): tek sekme, seri,
sayfalar arasi en az 3 sn, tarayici User-Agent'i; reklam/analitik istekleri engellenir.
Ana belge 403/406/429 ya da Imunify/"Bir dakika lutfen"/erisim engeli sayfasi donerse TUM
TUR durur (status "blocked"), hicbir istek tekrar denenmez. Ayni sitede art arda 3 zaman
asiminda o site birakilir.

Kullanim:
    python .agents/tools/site_visual_audit.py --json                 # gunluk dilim (tum siteler)
    python .agents/tools/site_visual_audit.py --all --site maltadil  # bir sitenin tamami
    python .agents/tools/site_visual_audit.py --plan --json          # yalniz sitemap okur, plani verir
    python .agents/tools/site_visual_audit.py --urls-file sec.json --out-dir DIR [--delay 3] [--json]
        # /site-check-up modu: secilen sayfalar; konsol/performans/ekran goruntusu/metin/kontak sayfasi
Cikti: data/site_audit/site-audit-YYYY-MM-DD.json + .md, ekran goruntuleri data/site_audit/shots/YYYY-MM-DD/
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
import time
import zlib
from datetime import date, datetime
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

TOOLS_DIR = Path(__file__).resolve().parent
ROOT = TOOLS_DIR.parent.parent
OUT_DIR = TOOLS_DIR / "data" / "site_audit"
PAGES_FILE = TOOLS_DIR / "data" / "site_walk" / "pages.json"

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36")
DELAY = 3.0
NAV_TIMEOUT = 45000
LOAD_WAIT = 20000
DAYS = 7
SITES = {
    "bilimevi": "https://www.bilimevi.com",
    "ingilteredil": "https://www.ingilteredil.com",
    "maltadil": "https://maltadil.com",
    "almanyadil": "https://almanyadil.com",
    "yurtdisilise": "https://www.yurtdisilise.com",
    "fortisabroad": "https://www.fortisabroad.com",
    "premiumvize": "https://premiumvize.com",
    "vagustravel": "https://vagustravel.com",
    "bisas": "https://bisasschool.com",
    "yde": "https://yde.com.tr",
}
SITEMAP_CANDIDATES = ("/sitemap_index.xml", "/sitemap.xml", "/sitemap", "/wp-sitemap.xml")
BLOCK_STATUSES = {403, 406, 429}
BLOCK_MARKERS = ("imunify360", "bir dakika lütfen", "access denied", "cf-challenge", "just a moment")
NOT_FOUND_MARKERS = ("sayfa bulunamad", "page not found", "404 not found", "error 404", "aradığınız sayfa")
SKIP_URL = re.compile(r"\.(pdf|jpe?g|png|webp|gif|svg|zip|docx?|xlsx?|mp4)(\?|$)"
                      r"|/wp-admin|/wp-login|/feed|/cart|/checkout|/my-account", re.I)
TRACKERS = ("google-analytics.com", "googletagmanager.com", "doubleclick.net", "facebook.net", "facebook.com/tr",
            "hotjar.com", "clarity.ms", "analytics.tiktok", "yandex.ru", "ads.linkedin")
NOISE_ERRORS = ("gtag", "fbq", "googletag", "hotjar", "clarity", "facebook", "tiktok", "recaptcha",
                "resizeobserver loop", "failed to load resource")


class Blocked(Exception):
    pass


# ---------------------------------------------------------------- sitemap / plan
def http_get(url: str) -> tuple[int, str]:
    req = Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip", "Accept-Language": "tr-TR,tr;q=0.9"})
    try:
        with urlopen(req, timeout=25) as r:
            raw = r.read()
            if raw[:2] == b"\x1f\x8b":
                raw = gzip.decompress(raw)
            return r.status, raw.decode("utf-8", "replace")
    except HTTPError as e:
        return e.code, ""
    except Exception:
        return 0, ""


def check_block(status: int, body: str, url: str) -> None:
    """Engel sayfasi: 403/406/429 ya da kucuk govdeli Imunify/erisim engeli sayfasi.
    reCAPTCHA kullanan normal sayfalar (200, buyuk govde) engel sayilmaz."""
    low = body[:20000].lower()
    marked = any(m in low for m in BLOCK_MARKERS)
    if status in BLOCK_STATUSES or (marked and (status != 200 or len(body) < 15000)):
        raise Blocked(f"{status} {url}")


def sitemap_urls(base: str) -> list[str]:
    queue: list[str] = []
    for cand in SITEMAP_CANDIDATES:
        st, body = http_get(base + cand)
        time.sleep(2)
        check_block(st, body, base + cand)
        if st == 200 and "<loc>" in body:
            queue = [base + cand]
            break
    host = urlsplit(base).netloc
    seen: set[str] = set()
    urls: list[str] = []
    while queue and len(seen) < 60:
        sm = queue.pop(0)
        if sm in seen:
            continue
        seen.add(sm)
        st, body = http_get(sm)
        time.sleep(2)
        check_block(st, body, sm)
        locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", body)
        if "<sitemapindex" in body:
            queue.extend(locs)
        else:
            urls.extend(u for u in locs if urlsplit(u).netloc == host and not SKIP_URL.search(u))
    return list(dict.fromkeys(urls))


def todays_slice(urls: list[str], base: str, fixed: list[str], day: int, all_pages: bool) -> list[str]:
    chosen = urls if all_pages else [u for u in urls if zlib.crc32(u.encode()) % DAYS == day]
    return list(dict.fromkeys([base + "/"] + fixed + chosen))


# ---------------------------------------------------------------- page checks (tarayicida)
MEASURE_JS = r"""
() => {
  const vw = window.innerWidth, de = document.documentElement;
  const sel = el => { let s = el.tagName.toLowerCase(); if (el.id) s += '#' + el.id;
    const c = (typeof el.className === 'string' ? el.className : '').trim().split(/\s+/).filter(Boolean).slice(0, 2);
    if (c.length) s += '.' + c.join('.'); return s; };
  const overflow = de.scrollWidth - de.clientWidth;
  let offenders = [];
  if (overflow > 4) {
    for (const el of document.body.querySelectorAll('*')) {
      const r = el.getBoundingClientRect();
      if (r.width > 0 && r.height > 0 && r.right > vw + 4) {
        const cs = getComputedStyle(el);
        if (cs.visibility === 'hidden' || cs.display === 'none') continue;
        offenders.push([sel(el), Math.round(r.right - vw), el]);
      }
    }
    // en distaki tasan ogeleri tut (bir ust oge zaten listedeyse cocuklari atla)
    offenders = offenders.filter(o => !offenders.some(p => p !== o && p[2].contains(o[2])))
                         .slice(0, 4).map(o => [o[0], o[1]]);
  }
  const imgs = [...document.images].filter(i => i.complete && i.naturalWidth === 0 && i.currentSrc
      && !i.currentSrc.startsWith('data:') && i.getBoundingClientRect().width > 0)
      .map(i => i.currentSrc).slice(0, 8);
  const text = (document.body ? document.body.innerText : '').replace(/\s+/g, ' ').trim();
  return {overflow, offenders, brokenImgs: imgs, textLen: text.length, title: document.title,
          sheets: document.styleSheets.length,
          bodyFont: document.body ? getComputedStyle(document.body).fontFamily : '',
          h1: (document.querySelector('h1') || {}).innerText || ''};
}
"""

FILTER_SEL = {
    "select": "select",
    "check": "input[type=checkbox],input[type=radio]",
    "button": '[data-filter],[class*="filt" i] button,[class*="filt" i] a[href^="#"],[class*="filt" i] li[data-value]',
}

FILTER_FIND_JS = r"""
(SEL) => {
  const inBox = el => !!el.closest('[class*="filt" i],[id*="filt" i],[aria-label*="filt" i],[data-filter],[class*="facet" i]');
  const badForm = el => { const f = el.closest('form'); if (!f) return false;
    if ((f.method || '').toLowerCase() === 'post') return true;
    return !!f.querySelector('input[type=email],input[type=tel],textarea'); };
  const vis = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const out = [];
  document.querySelectorAll(SEL.select).forEach((el, i) => {
    if (inBox(el) && !badForm(el) && vis(el) && el.options.length > 1) out.push({kind: 'select', i}); });
  document.querySelectorAll(SEL.check).forEach((el, i) => {
    if (inBox(el) && !badForm(el)) out.push({kind: 'check', i}); });
  document.querySelectorAll(SEL.button).forEach((el, i) => {
    if (vis(el) && !badForm(el)) out.push({kind: 'button', i}); });
  return out.slice(0, 6);
}
"""

FILTER_ACT_JS = r"""
([SEL, c]) => {
  const el = document.querySelectorAll(SEL[c.kind])[c.i];
  if (!el) return 'yok';
  if (c.kind === 'select') {
    const idx = el.selectedIndex === 1 ? 2 : 1;
    if (idx >= el.options.length) return 'yok';
    el.selectedIndex = idx;
    el.dispatchEvent(new Event('input', {bubbles: true}));
    el.dispatchEvent(new Event('change', {bubbles: true}));
    return el.options[idx].text.trim().slice(0, 40);
  }
  const lbl = el.closest('label') || (el.id && document.querySelector('label[for="' + el.id + '"]'));
  (lbl || el).click();
  return ((lbl || el).innerText || el.value || el.getAttribute('data-filter') || '').trim().slice(0, 40);
}
"""

STATE_JS = r"""
() => { const m = document.querySelector('main') || document.body;
  const t = (m.innerText || '').replace(/\s+/g, ' ');
  let h = 0; for (let i = 0; i < t.length; i++) h = (h * 31 + t.charCodeAt(i)) | 0;
  const shown = [...m.querySelectorAll('article,li,.card,[class*="item"],[class*="school"],[class*="okul"]')]
    .filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; }).length;
  return location.href + '|' + h + '|' + shown; }
"""


def own_host(u: str, host: str) -> bool:
    h = urlsplit(u).netloc
    bare = host.removeprefix("www.")
    return h == host or h == bare or h.endswith("." + bare)


def test_filters(page, url: str, filter_sigs: dict) -> dict | None:
    cands = page.evaluate(FILTER_FIND_JS, FILTER_SEL)
    if not cands:
        return None
    sig = ",".join(sorted({c["kind"] for c in cands})) + "|" + urlsplit(url).path.strip("/").split("/")[0]
    if filter_sigs.get(sig, 0) >= 3:  # ayni sablonda en fazla 3 sayfa
        return None
    filter_sigs[sig] = filter_sigs.get(sig, 0) + 1
    tried = []
    for c in cands[:2]:
        before = page.evaluate(STATE_JS)
        label = page.evaluate(FILTER_ACT_JS, [FILTER_SEL, c])
        if label == "yok":
            continue
        try:
            page.wait_for_load_state("networkidle", timeout=6000)
        except Exception:
            pass
        page.wait_for_timeout(1200)
        changed = page.evaluate(STATE_JS) != before
        tried.append((label, changed))
        if changed:
            return None
    if tried:
        return {"sev": "YUKSEK", "type": "filtre", "msg": "Filtre seçildi ama sonuçlar değişmedi",
                "detail": [f"denenen: {lbl or '(etiketsiz)'}" for lbl, _ in tried]}
    return None


PERF_INIT_JS = r"""
(() => {
  const pv = window.__pv = {lcp: null, cls: 0};
  try {
    new PerformanceObserver(l => { for (const e of l.getEntries()) pv.lcp = e.startTime; })
      .observe({type: 'largest-contentful-paint', buffered: true});
  } catch (e) {}
  try {
    let cur = 0, first = 0, last = 0;
    new PerformanceObserver(l => { for (const e of l.getEntries()) {
      if (e.hadRecentInput) continue;
      if (cur && e.startTime - last < 1000 && e.startTime - first < 5000) { cur += e.value; }
      else { cur = e.value; first = e.startTime; }
      last = e.startTime; if (cur > pv.cls) pv.cls = cur; } })
      .observe({type: 'layout-shift', buffered: true});
  } catch (e) {}
})();
"""

PERF_READ_JS = r"""
() => {
  const n = performance.getEntriesByType('navigation')[0];
  const res = performance.getEntriesByType('resource');
  let w = n ? (n.transferSize || 0) : 0;
  for (const r of res) w += r.transferSize || 0;
  const pv = window.__pv || {};
  return {ttfb: n ? n.responseStart : null, lcp: pv.lcp == null ? null : pv.lcp, cls: pv.cls == null ? null : pv.cls,
          weight_kb: w / 1024, requests: res.length + (n ? 1 : 0)};
}
"""

# Yazim kontrolu icin yalniz govde metni: form etiketi/placeholder/gizli/ekran-okuyucu metinleri disarida.
TEXT_EXCLUDE = ('form, label, input, select, textarea, button, script, style, noscript, template, '
                '.screen-reader-text, .sr-only, [aria-hidden="true"], .wpforms-container')
TEXT_JS = """() => {
  const b = document.body;
  const lang = document.documentElement.lang || '';
  if (!b) return {text: '', lang};
  const hidden = [];
  try {
    for (const el of b.querySelectorAll(%s)) { hidden.push([el, el.style.display]); el.style.display = 'none'; }
    return {text: b.innerText || '', lang};
  } finally {
    for (const [el, d] of hidden) el.style.display = d;
  }
}""" % json.dumps(TEXT_EXCLUDE)

# Olcum aracinin kendi hatalari (gezinme/baglam); sitenin JS hatasi degildir.
MEASURE_NOTE_MARKERS = ("execution context was destroyed", "target closed", "target page, context or browser has been closed",
                        "cannot read properties of null", "page.evaluate", "frame was detached",
                        "navigation", "most likely because of a navigation")


def is_measure_note(msg: str) -> bool:
    m = (msg or "").lower()
    return any(k in m for k in MEASURE_NOTE_MARKERS)


LAZY_SCROLL_JS = """async ({cap, steps, pause}) => {
  const h = () => Math.max(document.documentElement.scrollHeight, document.body ? document.body.scrollHeight : 0);
  const limit = Math.min(h(), cap);
  const step = Math.max(window.innerHeight || 600, 200);
  let y = 0, n = 0;
  while (y < limit && n < steps) {
    y += step; n += 1;
    window.scrollTo(0, y);
    await new Promise(r => setTimeout(r, pause));
  }
  window.scrollTo(0, 0);
  await new Promise(r => setTimeout(r, pause));
  return n;
}"""
IMAGES_DONE_JS = "() => [...document.images].every(i => i.complete)"


def warm_lazy_images(page, notes: list | None = None) -> None:
    """Tembel gorselleri yukle: adim adim asagi kaydir (<=4000px, <=20 adim), basa don, gorseller bitene dek (<=8 sn) bekle.
    Hicbir hata sayfayi dusurmez."""
    try:
        page.evaluate(LAZY_SCROLL_JS, {"cap": 4000, "steps": 20, "pause": 150})
        page.wait_for_function(IMAGES_DONE_JS, timeout=8000)
    except Exception as e:
        if notes is not None:
            notes.append(("lazy-bekleme: " + str(e).splitlines()[0])[:200])


def make_context(browser):
    """Tek tarayici baglami: UA, tr-TR, takipci engeli, performans gozlemcisi (gezinmeden once)."""
    ctx = browser.new_context(user_agent=UA, locale="tr-TR")
    ctx.add_init_script(PERF_INIT_JS)
    ctx.route("**/*", lambda route: route.abort()
              if any(t in route.request.url for t in TRACKERS) else route.continue_())
    return ctx


def slugify(url: str) -> str:
    sp = urlsplit(url)
    path = re.sub(r"[^a-z0-9]+", "-", sp.path.lower()).strip("-")[:80] or "ana-sayfa"
    return f"{path}-{zlib.crc32(sp.query.encode()):08x}"[:90] if sp.query else path


def perf_issues(m: dict) -> list[dict]:
    out: list[dict] = []
    lcp, cls, ttfb, kb = m.get("lcp_ms"), m.get("cls"), m.get("ttfb_ms"), m.get("weight_kb")
    if lcp is not None and lcp > 2500:
        out.append({"sev": "YUKSEK" if lcp > 4000 else "ORTA", "type": "performans-lcp",
                    "msg": f"En büyük içerik (LCP) geç görünüyor: {lcp / 1000:.1f} sn (hedef ≤ 2.5 sn)"})
    if cls is not None and cls > 0.1:
        out.append({"sev": "YUKSEK" if cls > 0.25 else "ORTA", "type": "performans-cls",
                    "msg": f"Sayfa yüklenirken kayıyor (CLS {cls:.2f}, hedef ≤ 0.1)"})
    if ttfb is not None and ttfb > 1800:
        out.append({"sev": "ORTA", "type": "performans-ttfb", "msg": f"Sunucu yanıtı yavaş: ilk bayt {ttfb / 1000:.1f} sn"})
    if kb is not None and kb > 5000:
        out.append({"sev": "ORTA", "type": "performans-agirlik", "msg": f"Sayfa ağır: {kb / 1024:.1f} MB indirildi"})
    return out


def is_third_party_console(loc_url: str, host: str) -> bool:
    if not loc_url or loc_url.startswith(("file:", "data:", "blob:", "about:", "chrome")):
        return False
    return not own_host(loc_url, host)


def save_evidence(page, ev: dict, slug: str, tag: str, full: bool = False) -> str:
    d = ev["out_dir"] / "shots" / ev["site"]
    d.mkdir(parents=True, exist_ok=True)
    name = f"{slug}-{tag}.jpg"
    if full:
        h = min(int(page.evaluate("Math.max(document.documentElement.scrollHeight, document.body ? document.body.scrollHeight : 0)")), 4000)
        page.screenshot(path=str(d / name), type="jpeg", quality=60, full_page=True,
                        clip={"x": 0, "y": 0, "width": 1366, "height": max(h, 1)})
    else:
        page.screenshot(path=str(d / name), type="jpeg", quality=60)
    return f"shots/{ev['site']}/{name}"


def audit_page(page, url: str, host: str, shots: Path, filter_sigs: dict, ev: dict | None = None) -> dict:
    issues: list[dict] = []
    js_errors: list[str] = []
    measure_notes: list[str] = []
    bad_assets: list[str] = []
    console_errors: list[str] = []
    extra: dict = {}

    def on_console(msg):
        try:
            if msg.type != "error":
                return
            t = msg.text or ""
            if any(n in t.lower() for n in NOISE_ERRORS):
                return
            if is_third_party_console((msg.location or {}).get("url", ""), host):
                return
            if len(console_errors) < 5:
                console_errors.append(t[:200])
        except Exception:
            pass

    def on_resp(r):
        try:
            if r.status >= 400 and own_host(r.url, host) and r.request.resource_type in ("stylesheet", "script", "font"):
                bad_assets.append(f"{r.status} {r.request.resource_type} {r.url}")
        except Exception:
            pass

    def on_err(e):
        msg = str(e)
        if is_measure_note(msg):
            measure_notes.append(msg[:200])
        elif not any(n in msg.lower() for n in NOISE_ERRORS):
            js_errors.append(msg[:200])

    def on_fail(rq):
        try:
            if own_host(rq.url, host) and rq.resource_type in ("stylesheet", "script", "font"):
                bad_assets.append(f"0 {rq.resource_type} {rq.url}")
        except Exception:
            pass

    page.on("response", on_resp)
    page.on("requestfailed", on_fail)
    page.on("pageerror", on_err)
    if ev is not None:
        page.on("console", on_console)
    try:
        page.set_viewport_size({"width": 1366, "height": 900})
        try:
            resp = page.goto(url, wait_until="domcontentloaded", timeout=NAV_TIMEOUT)
        except Exception as e:
            return {"url": url, "timeout": True, "console_errors": [],
                    "issues": [{"sev": "KRITIK", "type": "acilmiyor", "msg": f"Sayfa açılmadı: {str(e).splitlines()[0][:90]}"}]}
        status = resp.status if resp else 0
        check_block(status, page.content(), url)
        t0 = time.time()
        try:  # dis dosyalar (sohbet, harita, video) icin en fazla LOAD_WAIT ms bekle; asilirsa yavas say
            page.wait_for_load_state("load", timeout=LOAD_WAIT)
        except Exception:
            issues.append({"sev": "ORTA", "type": "yavas", "msg": f"Sayfa {LOAD_WAIT // 1000} sn'de tam yüklenmedi (ağır dosyalar)"})
        load_s = time.time() - t0
        if status >= 400:
            issues.append({"sev": "KRITIK", "type": "http", "msg": f"HTTP {status}"})
        warm_lazy_images(page, measure_notes)  # tembel gorseller: kaydir, basa don, yuklenmesini bekle
        if ev is not None:
            try:
                pm = page.evaluate(PERF_READ_JS)

                def rnd(key, nd):
                    return None if pm[key] is None else round(pm[key], nd)
                extra["metrics"] = {"ttfb_ms": rnd("ttfb", 0), "lcp_ms": rnd("lcp", 0), "cls": rnd("cls", 3),
                                    "weight_kb": rnd("weight_kb", 1), "requests": pm["requests"]}
                issues.extend(perf_issues(extra["metrics"]))
            except Exception:
                extra["metrics"] = {"ttfb_ms": None, "lcp_ms": None, "cls": None, "weight_kb": None, "requests": None}
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(300)
        d = page.evaluate(MEASURE_JS)
        if status == 200 and any(m in (d["title"] + " " + d["h1"]).lower() for m in NOT_FOUND_MARKERS):
            issues.append({"sev": "KRITIK", "type": "soft404", "msg": f"Sayfa 'bulunamadı' gösteriyor (başlık: {d['title'][:60]})"})
        css_fail = [a for a in bad_assets if " stylesheet " in a]
        if css_fail or d["sheets"] == 0 or "times new roman" in d["bodyFont"].lower():
            issues.append({"sev": "KRITIK", "type": "stilsiz", "msg": "CSS yüklenmedi, sayfa stilsiz görünüyor", "detail": css_fail[:3]})
        if status == 200 and d["textLen"] < 150:
            issues.append({"sev": "KRITIK", "type": "bos", "msg": f"Sayfa boş görünüyor ({d['textLen']} karakter metin)"})
        if d["overflow"] > 4:
            issues.append({"sev": "YUKSEK", "type": "kayma-masaustu", "msg": f"Masaüstünde sayfa yana {d['overflow']} px kayıyor",
                           "detail": [f"{s} (+{px}px)" for s, px in d["offenders"]]})
        if d["brokenImgs"]:
            issues.append({"sev": "YUKSEK", "type": "kirik-gorsel", "msg": f"{len(d['brokenImgs'])} kırık görsel", "detail": d["brokenImgs"][:5]})
        if ev is not None:
            slug = ev["slug"]
            extra["shots"] = {"masaustu": save_evidence(page, ev, slug, "masaustu"),
                              "tam": save_evidence(page, ev, slug, "tam", full=True)}
            try:
                td = page.evaluate(TEXT_JS)
            except Exception as e:
                measure_notes.append(("metin-okuma: " + str(e).splitlines()[0])[:200])
                td = {"text": "", "lang": ""}
            tdir = ev["out_dir"] / "text" / ev["site"]
            tdir.mkdir(parents=True, exist_ok=True)
            (tdir / f"{slug}.txt").write_text(td["text"], encoding="utf-8")
            extra["text_file"] = f"text/{ev['site']}/{slug}.txt"
            extra["lang"] = td["lang"]
            page.evaluate("window.scrollTo(0, 0)")
        page.set_viewport_size({"width": 375, "height": 812})
        page.wait_for_timeout(900)
        m = page.evaluate(MEASURE_JS)
        if ev is not None:
            extra["shots"]["mobil"] = save_evidence(page, ev, ev["slug"], "mobil")
        if m["overflow"] > 4:
            issues.append({"sev": "YUKSEK", "type": "kayma-mobil", "msg": f"Mobilde sayfa yana {m['overflow']} px kayıyor",
                           "detail": [f"{s} (+{px}px)" for s, px in m["offenders"]]})
        page.set_viewport_size({"width": 1366, "height": 900})
        page.wait_for_timeout(300)
        f = test_filters(page, url, filter_sigs)
        if f:
            issues.append(f)
        other = [a for a in bad_assets if " stylesheet " not in a]
        if other:
            issues.append({"sev": "ORTA", "type": "dosya-404", "msg": f"{len(other)} JS/font dosyası yüklenmedi", "detail": other[:4]})
        if js_errors:
            issues.append({"sev": "ORTA", "type": "js-hata", "msg": f"{len(js_errors)} JavaScript hatası", "detail": js_errors[:3]})
        visual = [i for i in issues if i["sev"] in ("KRITIK", "YUKSEK") and i["type"] != "filtre"]
        if visual:
            sp = urlsplit(url)
            stem = re.sub(r"[^a-z0-9]+", "-", (sp.netloc + sp.path).lower()).strip("-")[:90]
            shots.mkdir(parents=True, exist_ok=True)
            for w, h, tag in ((375, 812, "mobil"), (1366, 900, "masaustu")):
                page.set_viewport_size({"width": w, "height": h})
                page.wait_for_timeout(400)
                page.screenshot(path=str(shots / f"{stem}-{tag}.png"))
            shot = shots / stem
            visual[0]["shot"] = (shot.relative_to(ROOT) if shot.is_relative_to(ROOT) else shot).as_posix()
        return {"url": url, "status": status, "load_s": round(load_s, 1), "issues": issues,
                "console_errors": console_errors, "measure_notes": measure_notes[:5], **extra}
    finally:
        page.remove_listener("response", on_resp)
        page.remove_listener("requestfailed", on_fail)
        page.remove_listener("pageerror", on_err)
        if ev is not None:
            page.remove_listener("console", on_console)


# ---------------------------------------------------------------- run
def run(sites: list[str], all_pages: bool, limit: int | None, plan_only: bool) -> dict:
    today = date.today()
    day = today.toordinal() % DAYS
    fixed_all = json.loads(PAGES_FILE.read_text(encoding="utf-8")) if PAGES_FILE.exists() else {}
    res = {"status": "pass", "date": today.isoformat(), "day_slice": "tümü" if all_pages else f"{day + 1}/{DAYS}",
           "started": datetime.now().strftime("%H:%M"), "pages_checked": 0, "blocked_reason": "", "sites": {}}
    shots = OUT_DIR / "shots" / today.isoformat()
    plans: dict[str, list[str]] = {}
    try:
        for name in sites:
            base = SITES[name]
            urls = sitemap_urls(base)
            plan = todays_slice(urls, base, fixed_all.get(name, {}).get("pages", []), day, all_pages)
            plans[name] = plan[:limit] if limit else plan
            res["sites"][name] = {"sitemap_pages": len(urls), "planned": len(plans[name]), "checked": 0, "issues": []}
        if not plan_only:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                browser = p.chromium.launch()
                ctx = browser.new_context(user_agent=UA, locale="tr-TR")
                ctx.route("**/*", lambda route: route.abort()
                          if any(t in route.request.url for t in TRACKERS) else route.continue_())
                page = ctx.new_page()
                try:
                    for name, plan in plans.items():
                        host = urlsplit(SITES[name]).netloc
                        site = res["sites"][name]
                        filter_sigs: dict = {}
                        timeouts = 0
                        for url in plan:
                            r = audit_page(page, url, host, shots, filter_sigs)
                            site["checked"] += 1
                            res["pages_checked"] += 1
                            timeouts = timeouts + 1 if r.get("timeout") else 0
                            site["issues"].extend({"url": url, **i} for i in r["issues"])
                            time.sleep(DELAY)
                            if timeouts >= 3:
                                site["stopped"] = f"art arda 3 zaman aşımı ({url}); site bırakıldı"
                                break
                finally:
                    browser.close()
    except Blocked as e:
        res["status"] = "blocked"
        res["blocked_reason"] = f"Güvenlik duvarı/engel yanıtı: {e}. Tur durduruldu, hiçbir istek tekrarlanmadı."
    counts = {"KRITIK": 0, "YUKSEK": 0, "ORTA": 0}
    for v in res["sites"].values():
        for i in v["issues"]:
            counts[i["sev"]] += 1
    res["counts"] = counts
    if res["status"] != "blocked" and (counts["KRITIK"] or counts["YUKSEK"]):
        res["status"] = "fail"
    res["finished"] = datetime.now().strftime("%H:%M")
    res["summary"] = (f"{res['status']}: {res['pages_checked']} sayfa, {counts['KRITIK']} kritik, "
                      f"{counts['YUKSEK']} yüksek, {counts['ORTA']} orta"
                      + (f" — {res['blocked_reason']}" if res["blocked_reason"] else ""))
    return res


# ---------------------------------------------------------------- secim modu (/site-check-up)
def build_sheets(out_dir: Path, site: str, tiles: list[dict]) -> list[dict]:
    """6 karo/sayfa (2 sutun x 3 satir); karo = masaustu + mobil yan yana, ust seritte numara ve yol."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return []
    try:
        font = ImageFont.truetype("arial.ttf", 16)
    except Exception:
        font = ImageFont.load_default()
    dw, mw, strip = 560, 170, 26
    sheets: list[dict] = []
    (out_dir / "sheets").mkdir(parents=True, exist_ok=True)
    th = int(900 * dw / 1366) + strip
    tw = dw + mw + 6
    for k in range(0, len(tiles), 6):
        chunk = tiles[k:k + 6]
        canvas = Image.new("RGB", (tw * 2 + 6, (th + 6) * 3), "white")
        draw = ImageDraw.Draw(canvas)
        for j, t in enumerate(chunk):
            x, y = (j % 2) * (tw + 6), (j // 2) * (th + 6)
            draw.rectangle([x, y, x + tw, y + strip], fill=(31, 41, 79))
            draw.text((x + 6, y + 4), f"{t['n']:02d}  {urlsplit(t['url']).path or '/'}"[:70], fill="white", font=font)
            for tag, w, ox in (("masaustu", dw, 0), ("mobil", mw, dw + 6)):
                rel = t["shots"].get(tag)
                if not rel or not (out_dir / rel).exists():
                    continue
                with Image.open(out_dir / rel) as im:
                    im = im.convert("RGB")
                    im = im.resize((w, max(1, int(im.height * w / im.width))))
                    canvas.paste(im.crop((0, 0, w, th - strip)), (x + ox, y + strip))
        name = f"sheets/{site}-{k // 6 + 1:02d}.jpg"
        canvas.save(out_dir / name, quality=70)
        sheets.append({"file": name, "tiles": [{"n": t["n"], "url": t["url"]} for t in chunk]})
    return sheets


def run_selection(selection: dict, out_dir: Path, delay: float = DELAY, resume: bool = False) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    res = {"status": "pass", "blocked_reason": "", "pages_checked": 0, "sites": {}}
    sites = selection.get("sites", {})
    for name, v in sites.items():
        res["sites"][name] = {"checked": 0, "planned": len(v.get("pages", [])), "sheets": []}
    counts = {"KRITIK": 0, "YUKSEK": 0, "ORTA": 0}
    empty_metrics = {"ttfb_ms": None, "lcp_ms": None, "cls": None, "weight_kb": None, "requests": None}
    done: dict = {}
    if resume and (out_dir / "audit.jsonl").exists():
        for ln in (out_dir / "audit.jsonl").read_text(encoding="utf-8").splitlines():
            if ln.strip():
                d = json.loads(ln)
                done[d["url"]] = d
    from playwright.sync_api import sync_playwright, Error as PwError
    with sync_playwright() as p, (out_dir / "audit.jsonl").open("a" if resume else "w", encoding="utf-8") as jl:
        browser = p.chromium.launch()
        try:
            page = make_context(browser).new_page()
            try:
                for name, v in sites.items():
                    host = urlsplit(v["base"]).netloc
                    site = res["sites"][name]
                    filter_sigs: dict = {}
                    timeouts = 0
                    tiles: list[dict] = []
                    try:
                        for pg in v.get("pages", []):
                            url = pg["url"]
                            if url in done:
                                d = done[url]
                                site["checked"] += 1
                                res["pages_checked"] += 1
                                for i in d.get("issues", []):
                                    counts[i["sev"]] += 1
                                if d.get("shots"):
                                    tiles.append({"n": len(tiles) + 1, "url": url, "shots": d["shots"]})
                                continue
                            ev = {"out_dir": out_dir, "site": name, "slug": slugify(url)}
                            try:
                                r = audit_page(page, url, host, out_dir / "issue-shots" / name, filter_sigs, ev)
                            except PwError as e:
                                # sayfa olcum sirasinda kendi kendine yonlendi vb.; turu bozma, sayfaya not dus
                                r = {"status": None, "issues": [], "measure_notes": [
                                     "Sayfa ölçüm sırasında kendiliğinden başka adrese geçti/yenilendi: "
                                     + str(e).splitlines()[0][:150]]}
                                page = make_context(browser).new_page()
                            site["checked"] += 1
                            res["pages_checked"] += 1
                            timeouts = timeouts + 1 if r.get("timeout") else 0
                            for i in r["issues"]:
                                counts[i["sev"]] += 1
                            line = {"site": name, "url": url, "type": pg.get("type"), "status": r.get("status"),
                                    "lang": r.get("lang"), "load_s": r.get("load_s"),
                                    "metrics": r.get("metrics") or empty_metrics,
                                    "issues": r["issues"], "console_errors": r.get("console_errors", []),
                                    "measure_notes": r.get("measure_notes", []),
                                    "shots": r.get("shots"), "text_file": r.get("text_file")}
                            jl.write(json.dumps(line, ensure_ascii=False) + "\n")
                            jl.flush()
                            if r.get("shots"):
                                tiles.append({"n": len(tiles) + 1, "url": url, "shots": r["shots"]})
                            time.sleep(delay)
                            if timeouts >= 3:
                                site["stopped"] = f"art arda 3 zaman aşımı ({url}); site bırakıldı"
                                break
                    finally:
                        site["sheets"] = build_sheets(out_dir, name, tiles) if tiles else []
            except Blocked as e:
                res["status"] = "blocked"
                res["blocked_reason"] = f"Güvenlik duvarı/engel yanıtı: {e}. Tur durduruldu, hiçbir istek tekrarlanmadı."
        finally:
            browser.close()
    res["counts"] = counts
    if res["status"] != "blocked" and (counts["KRITIK"] or counts["YUKSEK"]):
        res["status"] = "fail"
    (out_dir / "audit-summary.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


SEV_TR = {"KRITIK": "Kritik", "YUKSEK": "Yüksek", "ORTA": "Orta"}


def to_markdown(res: dict) -> str:
    out = [f"# Site denetimi — {res['date']} (dilim {res['day_slice']}, {res['started']}–{res['finished']})", "",
           f"**{res['summary']}**", ""]
    for sev in ("KRITIK", "YUKSEK", "ORTA"):
        rows = [(n, i) for n, v in res["sites"].items() for i in v["issues"] if i["sev"] == sev]
        if not rows:
            continue
        out += [f"## {SEV_TR[sev]} ({len(rows)})", ""]
        for n, i in rows:
            line = f"- **{n}** · [{i['url']}]({i['url']}) — {i['msg']}"
            if i.get("detail"):
                line += " · " + "; ".join(map(str, i["detail"]))[:300]
            if i.get("shot"):
                line += f" · ekran: `{i['shot']}-mobil.png`"
            out.append(line)
        out.append("")
    out += ["## Kapsam", "", "| Site | Sitemap | Bugün | Gezildi | Not |", "|---|---:|---:|---:|---|"]
    for n, v in res["sites"].items():
        out.append(f"| {n} | {v['sitemap_pages']} | {v['planned']} | {v['checked']} | {v.get('stopped', '')} |")
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="Urun sitelerini tarayicida gezip gorsel/islevsel hata arar.")
    ap.add_argument("--site", action="append", choices=list(SITES), help="yalniz bu site(ler); tekrarlanabilir")
    ap.add_argument("--all", action="store_true", help="gunluk dilim yerine tum sayfalar")
    ap.add_argument("--limit", type=int, help="site basina en fazla sayfa")
    ap.add_argument("--plan", action="store_true", help="yalniz sitemap'leri okuyup plani ver")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--urls-file", help="secim JSON'u ({sites:{ad:{base,pages:[{url,type}]}}}); /site-check-up modu")
    ap.add_argument("--out-dir", help="--urls-file modunda cikti klasoru")
    ap.add_argument("--delay", type=float, default=DELAY, help="sayfalar arasi bekleme (sn, varsayilan 3)")
    ap.add_argument("--resume", action="store_true", help="audit.jsonl icindeki sayfalari atla, kaldigi yerden devam et")
    a = ap.parse_args()
    if a.urls_file:
        if not a.out_dir:
            ap.error("--urls-file icin --out-dir gerekli")
        sel = json.loads(Path(a.urls_file).read_text(encoding="utf-8"))
        r = run_selection(sel, Path(a.out_dir), a.delay, a.resume)
        if a.json:
            print(json.dumps(r, ensure_ascii=False, indent=1))
        else:
            print(f"{r['status']}: {r['pages_checked']} sayfa" + (f" — {r['blocked_reason']}" if r["blocked_reason"] else ""))
        return {"pass": 0, "fail": 1, "blocked": 2}[r["status"]]
    res = run(a.site or list(SITES), a.all, a.limit, a.plan)
    if not a.plan:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        stem = OUT_DIR / f"site-audit-{res['date']}"
        stem.with_suffix(".json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        stem.with_suffix(".md").write_text(to_markdown(res), encoding="utf-8")
        res["report"] = stem.with_suffix(".md").relative_to(ROOT).as_posix()
    if a.json:
        brief = {k: v for k, v in res.items() if k != "sites"}
        brief["sites"] = {n: {k: v for k, v in s.items() if k != "issues"} | {"issue_count": len(s["issues"])}
                          for n, s in res["sites"].items()}
        print(json.dumps(brief, ensure_ascii=False, indent=1))
    else:
        print(res["summary"])
    return {"pass": 0, "fail": 1, "blocked": 2}[res["status"]]


if __name__ == "__main__":
    sys.exit(main())
