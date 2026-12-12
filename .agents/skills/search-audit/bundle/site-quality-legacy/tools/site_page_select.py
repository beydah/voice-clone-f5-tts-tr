#!/usr/bin/env python3
"""Site basina "en onemli N sayfayi" secer (tarayici taramasindan once).

Her site icin: ana sayfa HTML'i (1 istek) -> <nav>/<header>/<footer> ic linkleri ("menu"
sayfalari) + sitemap'ler. Her URL tipe ayrilir (ana/liste/icerik/okul/kurumsal/diger),
sonra tipler arasi esit dagitilarak, tip icinde sig ve menuden linkli sayfalar oncelikle,
alt klasorlere yayilarak N sayfa secilir. Rastgelelik yok (URL hash'i ile deterministik).

Guvenlik (01_product-manager RULES.md "Canli sunucu guvenlik duvari"): seri istek, en az
2 sn ara, tarayici UA'si; 403/406/429 ya da kucuk Imunify/"Bir dakika lutfen"/erisim-engeli
sayfasi gelirse TUM TUR durur (status "blocked"), hicbir istek tekrar denenmez.

Kullanim:
    python .agents/tools/site_page_select.py --config cfg.json --out selection.json [--site NAME ...] [--per-site 25] [--json]
config.json: {"sites": {"bilimevi": "https://www.bilimevi.com"}, "pages_per_site": 25, "delay_s": 3}
Cikti (--out): {"status","date","per_site","blocked_reason","sites":{NAME:{"base","sitemap_pages","pages":[{url,type,reason}],"distribution"}}}
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
import time
import zlib
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36")
SITEMAP_CANDIDATES = ("/sitemap_index.xml", "/sitemap.xml", "/sitemap", "/wp-sitemap.xml")
MAX_SITEMAPS = 60
MAX_MENU = 8
MIN_DELAY = 2.0
BLOCK_STATUSES = {403, 406, 429}
BLOCK_MARKERS = ("imunify360", "bir dakika lütfen", "access denied", "cf-challenge", "just a moment")
SKIP_URL = re.compile(
    r"\.(pdf|jpe?g|png|webp|gif|svg|zip|docx?|xlsx?|mp4|xml)(\?|$)"
    r"|/wp-admin|/wp-login|/wp-json|/feed(/|$)|/cart|/sepet|/checkout|/odeme|/my-account|/login|/giris"
    r"|/tag/|/etiket/|/author/|/yazar/|/page/\d+|[?#]", re.I)
TYPES = ("ana", "liste", "icerik", "okul", "kurumsal", "diger")
FILL_TYPES = ("liste", "icerik", "okul", "kurumsal", "diger")


class Blocked(Exception):
    pass


# ---------------------------------------------------------------- ag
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
    low = body[:20000].lower()
    marked = any(m in low for m in BLOCK_MARKERS)
    if status in BLOCK_STATUSES or (marked and (status != 200 or len(body) < 15000)):
        raise Blocked(f"{status} {url}")


# ---------------------------------------------------------------- saf fonksiyonlar
def host_key(url: str) -> str:
    h = urlsplit(url).netloc.lower()
    return h[4:] if h.startswith("www.") else h


def normalize(url: str) -> str:
    s = urlsplit(url)
    return f"{s.scheme}://{s.netloc}{s.path or '/'}"


def is_skipped(url: str) -> bool:
    return bool(SKIP_URL.search(url))


class _LinkParser(HTMLParser):
    ZONES = ("nav", "header", "footer")

    def __init__(self) -> None:
        super().__init__()
        self.depth = 0
        self.hrefs: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self.ZONES:
            self.depth += 1
        elif tag == "a" and self.depth > 0:
            href = dict(attrs).get("href")
            if href:
                self.hrefs.append(href)

    def handle_endtag(self, tag):
        if tag in self.ZONES and self.depth > 0:
            self.depth -= 1


def extract_menu_links(html: str, base: str) -> list[str]:
    """<nav>/<header>/<footer> icindeki ayni-host linkler (sirali, tekil, temiz)."""
    p = _LinkParser()
    try:
        p.feed(html)
    except Exception:
        pass
    out: list[str] = []
    for h in p.hrefs:
        if h.startswith(("mailto:", "tel:", "javascript:", "#")):
            continue
        u = urljoin(base + "/", h)
        if urlsplit(u).scheme not in ("http", "https") or host_key(u) != host_key(base):
            continue
        if is_skipped(u):
            continue
        u = normalize(u)
        if u not in out:
            out.append(u)
    return out


def parse_sitemap(xml: str) -> tuple[bool, list[str]]:
    """(sitemap_index_mi, [<loc> listesi])."""
    locs = re.findall(r"<loc>\s*(?:<!\[CDATA\[)?\s*([^<\s\]]+)\s*(?:\]\]>)?\s*</loc>", xml)
    return "<sitemapindex" in xml, locs


# Siniflandirma tablosu ------------------------------------------------------
CORP_RE = re.compile(r"hakkimizda|hakkinda|about|iletisim|contact|^sss$|faq|sikca|kvkk|gizlilik|privacy|"
                     r"cerez|ekip|team|franchise|bayilik|insan-kaynaklari|kariyer|career|referans", re.I)
CONTENT_ROOTS = {"blog", "haber", "haberler", "rehber", "rehberler", "makale", "makaleler", "news", "post", "yazilar"}
LIST_ROOTS_1 = {"okullar", "programlar", "urunler", "kurslar", "ulkeler", "sehirler", "schools", "programs",
                "products", "courses", "hizmetler", "vize", "vizeler"}          # derinlik 1 = liste, ustu = okul
LIST_ROOTS_2 = {"yurtdisi_dil_okullari", "yurtdisi-dil-okullari", "dil-okullari", "ulke", "sehir"}  # derinlik <=2 = liste
CATEGORY_ROOTS = {"kategori", "category", "kategoriler", "categories"}
SITEMAP_HINTS = (                       # (sitemap dosya adi deseni, tip)
    (re.compile(r"post|blog|news|haber|article|makale|rehber", re.I), "icerik"),
    (re.compile(r"product|okul|school|program|course|kurs|urun", re.I), "okul"),
    (re.compile(r"categor|kategori|taxonom|archive", re.I), "liste"),
)


def classify(url: str, sitemap_name: str = "") -> str:
    segs = [s for s in urlsplit(url).path.split("/") if s]
    if not segs:
        return "ana"
    low = [s.lower() for s in segs]
    if len(segs) <= 2 and CORP_RE.search(low[-1]):
        return "kurumsal"
    root, depth = low[0], len(low)
    if root in CATEGORY_ROOTS:
        return "liste"
    if root in CONTENT_ROOTS:
        return "liste" if depth == 1 else "icerik"
    if root in LIST_ROOTS_2:
        return "liste" if depth <= 2 else "okul"
    if root in LIST_ROOTS_1:
        return "liste" if depth == 1 else "okul"
    name = sitemap_name.lower()
    if "page" not in name:              # page-sitemap yola gore; digerleri dosya adina gore
        for rx, typ in SITEMAP_HINTS:
            if rx.search(name):
                return typ
    return "liste" if depth == 1 and "page" in name else "diger"


def _hkey(url: str) -> int:
    return zlib.crc32(url.encode())


def _spread(cands: list[dict], linked: set[str]) -> list[dict]:
    """Tip ici sira: linkli > sig > hash; sonra ust klasore gore round-robin."""
    def depth(u: str) -> int:
        return len([s for s in urlsplit(u).path.split("/") if s])
    ordered = sorted(cands, key=lambda c: (c["url"] not in linked, depth(c["url"]), _hkey(c["url"])))
    buckets: dict[str, list[dict]] = {}
    for c in ordered:
        segs = [s for s in urlsplit(c["url"]).path.split("/") if s]
        buckets.setdefault("/".join(segs[:-1]) or "/", []).append(c)
    out: list[dict] = []
    queues = list(buckets.values())
    while queues:
        for q in queues:
            out.append(q.pop(0))
        queues = [q for q in queues if q]
    return out


def select(pages: list[dict], menu_urls: list[str], n: int = 25) -> list[dict]:
    """pages: [{"url","type"}]; menu_urls: menuden linkli URL'ler. Doner [{url,type,reason}]."""
    by_url: dict[str, dict] = {}
    for p in pages:
        if not is_skipped(p["url"]):
            by_url.setdefault(p["url"], p)
    for u in menu_urls:
        by_url.setdefault(u, {"url": u, "type": classify(u)})
    homepage = next((u for u, p in by_url.items() if p["type"] == "ana"), None)
    chosen: list[dict] = []
    taken: set[str] = set()
    if homepage:
        chosen.append({"url": homepage, "type": "ana", "reason": "ana"})
        taken.add(homepage)
    linked = {u for u in menu_urls if u in by_url}
    # menu sayfalari: liste + kurumsal oncelikli, en fazla MAX_MENU
    menu_c = [by_url[u] for u in menu_urls if u in by_url and u not in taken]
    menu_c.sort(key=lambda c: (c["type"] not in ("liste", "kurumsal"),))
    menu_picks = 0
    for c in menu_c:
        if len(chosen) >= n or menu_picks >= MAX_MENU:
            break
        chosen.append({**c, "reason": "menu"})
        taken.add(c["url"])
        menu_picks += 1
    # kalan: en az dolu tipten sirayla
    pools = {t: _spread([p for p in by_url.values() if p["type"] == t and p["url"] not in taken], linked)
             for t in FILL_TYPES}
    counts = {t: sum(1 for c in chosen if c["type"] == t) for t in FILL_TYPES}
    while len(chosen) < n:
        avail = [t for t in FILL_TYPES if pools[t]]
        if not avail:
            break
        t = min(avail, key=lambda x: (counts[x], FILL_TYPES.index(x)))
        c = pools[t].pop(0)
        chosen.append({"url": c["url"], "type": t, "reason": "sitemap"})
        counts[t] += 1
    return chosen


def distribution(pages: list[dict]) -> dict[str, int]:
    return {t: sum(1 for p in pages if p["type"] == t) for t in TYPES if any(p["type"] == t for p in pages)}


# ---------------------------------------------------------------- site turu
def select_site(base: str, n: int, fetch, pause) -> tuple[dict, str]:
    """Bir site: ana sayfa + sitemap. Blocked ise (kismi sonuc, sebep) doner."""
    base = base.rstrip("/")
    menu: list[str] = []
    cands: dict[str, dict] = {base + "/": {"url": base + "/", "type": "ana"}}
    reason = ""
    n_sitemap = 0
    host = host_key(base)
    first = True

    def get(url: str) -> tuple[int, str]:
        nonlocal first
        if not first:
            pause()
        first = False
        st, body = fetch(url)
        check_block(st, body, url)
        return st, body

    def result() -> dict:
        sel = select(list(cands.values()), menu, n)
        return {"base": base, "sitemap_pages": n_sitemap, "pages": sel, "distribution": distribution(sel)}

    try:
        st, html = get(base + "/")
        if st == 200:
            menu = extract_menu_links(html, base)
        queue: list[str] = []
        for cand in SITEMAP_CANDIDATES:
            st, body = get(base + cand)
            if st == 200 and "<loc>" in body:
                queue = [base + cand]
                cache = {base + cand: body}
                break
        else:
            cache = {}
        seen: set[str] = set()
        while queue and len(seen) < MAX_SITEMAPS:
            sm = queue.pop(0)
            if sm in seen:
                continue
            seen.add(sm)
            body = cache.get(sm)
            if body is None:
                st, body = get(sm)
                if st != 200:
                    continue
            is_index, locs = parse_sitemap(body)
            if is_index:
                queue.extend(locs)
                continue
            name = sm.rsplit("/", 1)[-1]
            for u in locs:
                if host_key(u) != host or is_skipped(u):
                    continue
                u = normalize(u)
                if u not in cands:
                    cands[u] = {"url": u, "type": classify(u, name)}
                    n_sitemap += 1
    except Blocked as b:
        reason = str(b)
    return result(), reason


def run(config: dict, only: list[str] | None = None, per_site: int | None = None, fetch=http_get, sleep=time.sleep) -> dict:
    n = int(per_site or config.get("pages_per_site") or 25)
    delay = max(MIN_DELAY, float(config.get("delay_s") or 3))
    sites = config.get("sites") or {}
    if only:
        sites = {k: v for k, v in sites.items() if k in only}
    out = {"status": "ok", "date": date.today().isoformat(), "per_site": n, "blocked_reason": "", "sites": {}}
    if not sites:
        out["status"] = "error"
        out["blocked_reason"] = ""
        out["error"] = "config'te site yok"
        return out
    for name, base in sites.items():
        res, reason = select_site(base, n, fetch, lambda: sleep(delay))
        out["sites"][name] = res
        if reason:
            out["status"] = "blocked"
            out["blocked_reason"] = f"{name}: {reason}"
            break
    return out


def format_table(res: dict) -> str:
    lines = [f"status={res['status']} per_site={res['per_site']}" +
             (f" BLOCKED {res['blocked_reason']}" if res["blocked_reason"] else "")]
    for name, s in res["sites"].items():
        dist = ", ".join(f"{t}={c}" for t, c in s["distribution"].items())
        lines.append(f"\n== {name} ({s['base']}) sitemap={s['sitemap_pages']} secilen={len(s['pages'])} | {dist}")
        for t in TYPES:
            urls = [p["url"] for p in s["pages"] if p["type"] == t]
            if urls:
                lines.append(f"  [{t}] {len(urls)}")
                lines.extend(f"    {u}" for u in urls)
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Site basina en onemli N sayfayi secer (salt okunur, seri, >=2 sn arali).")
    ap.add_argument("--config", required=True, help="config.json (sites, pages_per_site, delay_s)")
    ap.add_argument("--out", required=True, help="selection.json yolu")
    ap.add_argument("--site", nargs="*", help="yalniz bu siteler")
    ap.add_argument("--per-site", type=int, help="site basina sayfa (varsayilan config ya da 25)")
    ap.add_argument("--json", action="store_true", help="kompakt JSON yazdir")
    a = ap.parse_args(argv)
    try:
        cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    except Exception as e:
        res = {"status": "error", "error": f"config okunamadi: {e}"}
        print(json.dumps(res, ensure_ascii=False))
        return 1
    res = run(cfg, a.site, a.per_site)
    outp = Path(a.out)
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, separators=(",", ":")) if a.json else format_table(res))
    return 0 if res["status"] == "ok" else 2


if __name__ == "__main__":
    sys.exit(main())
