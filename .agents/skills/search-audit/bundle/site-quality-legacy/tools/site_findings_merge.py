#!/usr/bin/env python3
"""site_findings_merge: Olcum, yazim adaylari ve Haiku tasarim notlarini tek bir findings.json'da birlestirir.

Kullanim:
  python .agents/tools/site_findings_merge.py --dir <dir> [--out <dir>/findings.json] [--json]

Girdiler (<dir> icinde): audit.jsonl, audit-summary.json, spell.json, design-*.json, selection.json.
Eksik opsiyonel dosya/anahtarlar tolere edilir. Salt okunur: yalniz --out dosyasini yazar.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import re
import sys
import unicodedata

SEV_ORDER = {"KRITIK": 0, "YUKSEK": 1, "ORTA": 2}
SEV_LABEL = {"KRITIK": "Kritik", "YUKSEK": "Yüksek", "ORTA": "Orta"}

# tip -> (kategori, kisa baslik, aksiyon sablonu, kim, ofansif secici sayfaya ozel mi)
# {off}: sorunlu eleman/ayrinti, {msg}: ham mesaj.
TYPE_TABLE = {
    "http": ("sayfa", "Sayfa hata kodu veriyor", "Hata veren sayfayı düzelt ya da doğru adrese yönlendir (301): {msg}", "Yazılımcı", True),
    "soft404": ("sayfa", "Sayfa 'bulunamadı' diyor ama hata kodu vermiyor", "Bulunamayan içerik için gerçek 404 kodu döndür ya da sayfayı geri getir", "Yazılımcı", True),
    "bos": ("sayfa", "Sayfa boş ya da çok az içerik var", "Boş görünen sayfanın içeriğini doldur ya da sayfayı kaldırıp yönlendir", "İçerik", True),
    "stilsiz": ("sayfa", "Sayfa stilsiz (CSS yüklenmemiş) görünüyor", "Sayfanın stil dosyasının (CSS) yüklenmesini sağla; dosya yolunu ve sunucu yanıtını kontrol et", "Yazılımcı", True),
    "dosya-404": ("sayfa", "Sayfanın kullandığı bir dosya bulunamıyor", "Bulunamayan dosyayı ({off}) yerine koy ya da sayfadaki bağlantıyı düzelt", "Yazılımcı", False),
    "kayma-masaustu": ("tasarim", "Masaüstünde yana kayma var", "Masaüstünde yana kaymaya yol açan {off} genişliğini %100 ile sınırla", "Tasarım", False),
    "kayma-mobil": ("tasarim", "Mobilde yana kayma var", "Mobilde yana kaymaya yol açan {off} genişliğini %100 ile sınırla", "Tasarım", False),
    "kirik-gorsel": ("tasarim", "Görsel yüklenmiyor", "Yüklenmeyen görseli ({off}) yenisiyle değiştir ya da adresini düzelt", "Yazılımcı", False),
    "haiku-tasarim": ("tasarim", "Görsel tasarım sorunu", "Tasarım notunu gider: {msg}", "Tasarım", False),
    "filtre": ("islev", "Filtre çalışmıyor", "Filtrenin ({off}) sonuçları daraltmasını sağla; seçim yapınca liste değişmiyor", "Yazılımcı", False),
    "js-hata": ("islev", "Sayfada JavaScript hatası var", "JavaScript hatasını gider: {off}", "Yazılımcı", False),
    "console": ("console", "Tarayıcı konsolunda hata var", "Konsol hatasını gider: {off}", "Yazılımcı", False),
    "yavas": ("performans", "Sayfa yavaş yükleniyor", "Yavaş yüklenen sayfanın yükleme süresini kısalt (görselleri küçült, gereksiz betikleri ertele)", "Yazılımcı", True),
    "performans-lcp": ("performans", "Ana içerik geç görünüyor (LCP)", "En büyük görseli/başlığı daha erken yükle: görseli küçült, önyükleme (preload) ekle", "Yazılımcı", True),
    "performans-cls": ("performans", "Sayfa yüklenirken içerik oynuyor (CLS)", "Görsellere ve reklam/slider alanlarına sabit boyut (width/height) ver", "Tasarım", True),
    "performans-ttfb": ("performans", "Sunucu geç yanıt veriyor (TTFB)", "Sunucu yanıt süresini kısalt (önbellek, veritabanı sorguları, hosting)", "Yazılımcı", True),
    "performans-agirlik": ("performans", "Sayfa çok ağır", "Sayfa ağırlığını azalt: görselleri sıkıştır, kullanılmayan betikleri kaldır", "Yazılımcı", True),
}
SPELL_RULES = {
    "turkce-buyuk-harf": ("Büyük harfle Türkçe karakter hatası", "YUKSEK"),
    "mojibake": ("Bozuk karakter (kodlama hatası)", "YUKSEK"),
    "tekrar": ("Tekrarlanan kelime", "ORTA"),
    "yer-tutucu": ("Yer tutucu metin kalmış", "YUKSEK"),
    "sozlukte-yok": ("Sözlükte olmayan kelime", "ORTA"),
}
TRUSTED_RULES = {"turkce-buyuk-harf", "mojibake", "tekrar", "yer-tutucu"}
# Sayfaya ozel (detaysiz) tipler: gruplamada ayrinti anahtara girmez
PAGE_LEVEL = {t for t, v in TYPE_TABLE.items() if v[4]}


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "site"


def norm(s) -> str:
    s = re.sub(r"https?://\S+", "URL", str(s or ""))
    s = re.sub(r"\d+(\.\d+)?", "#", s.lower())
    return re.sub(r"\s+", " ", s).strip()[:200]


def percentile(vals, p):
    v = sorted(x for x in vals if isinstance(x, (int, float)))
    if not v:
        return None
    k = (len(v) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(v) - 1)
    return round(v[lo] + (v[hi] - v[lo]) * (k - lo), 2)


def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def read_jsonl(path):
    rows = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        rows.append(json.loads(line))
                    except ValueError:
                        pass
    except OSError:
        pass
    return rows


class Group:
    def __init__(self, category, ftype, sev, title, msg, detail):
        self.category, self.type, self.sev = category, ftype, sev
        self.title, self.msg, self.detail = title, msg, detail
        self.urls, self.evidence = [], []
        self.extra = {}

    def add(self, url, sev, evid=None):
        if url and url not in self.urls:
            self.urls.append(url)
        if SEV_ORDER.get(sev, 9) < SEV_ORDER.get(self.sev, 9):
            self.sev = sev
        for e in evid or []:
            if e and e not in self.evidence and len(self.evidence) < 3:
                self.evidence.append(e)


def pick_shots(shots, pref, base):
    out = []
    shots = shots or {}
    for k in (pref, "tam", "masaustu", "mobil"):
        p = shots.get(k)
        if p and p not in out and os.path.exists(os.path.join(base, p)):
            out.append(p)
    return out[:1]


def first_detail(issue):
    d = issue.get("detail")
    if isinstance(d, list) and d:
        return str(d[0])
    if isinstance(d, str) and d:
        return d
    return ""


MEASURE_MARKERS = ("execution context was destroyed", "target closed", "cannot read properties of null",
                   "page.evaluate", "frame was detached", "most likely because of a navigation",
                   "kendiliğinden başka adrese")


def is_measure_only(iss: dict) -> bool:
    """js-hata kaydinin tum ayrintilari olcum/gezinme istisnasiysa True (measure_notes ayri tutulur, bulgu uretmez)."""
    parts = [str(x).lower() for x in (iss.get("detail") or [])] or [str(iss.get("msg", "")).lower()]
    return all(any(k in p for k in MEASURE_MARKERS) for p in parts)


def build_site(name, rows, sel, spell, designs, base):
    groups: dict[tuple, Group] = {}

    def grp(key, *a):
        if key not in groups:
            groups[key] = Group(*a)
        return groups[key]

    for r in rows:
        url = r.get("url", "")
        shots = r.get("shots") or {}
        for iss in r.get("issues") or []:
            t = iss.get("type", "")
            if t == "js-hata" and is_measure_only(iss):
                continue  # olcum aracinin kendi hatasi (eski audit.jsonl dosyalari icin); site sorunu degil
            cat, title, _, _, _ = TYPE_TABLE.get(t, ("sayfa", t or "Sorun", "", "Yazılımcı", True))
            off = first_detail(iss)
            key = (cat, t, norm(iss.get("msg")) if t in PAGE_LEVEL else norm(iss.get("msg")) + "|" + norm(off))
            g = grp(key, cat, t, iss.get("sev", "ORTA"), title, iss.get("msg", ""), iss.get("detail") or [])
            pref = "mobil" if t.endswith("mobil") else "masaustu"
            g.add(url, iss.get("sev", "ORTA"), pick_shots(shots, pref, base))
        for msg in r.get("console_errors") or []:
            key = ("console", "console", norm(msg))
            g = grp(key, "console", "console", "YUKSEK", TYPE_TABLE["console"][1], str(msg)[:300], [str(msg)[:300]])
            g.add(url, "YUKSEK", pick_shots(shots, "masaustu", base))

    # Haiku tasarim notlari + yazim kararlari
    verdicts_url, verdicts_word = {}, {}
    for d in designs:
        for v in d.get("spell_verdicts") or []:
            w = str(v.get("word", "")).lower()
            verdicts_url[(v.get("url"), w)] = v
            verdicts_word.setdefault(w, []).append(v.get("verdict"))
        for f in d.get("findings") or []:
            sev = f.get("sev", "ORTA")
            ev = [f["evidence"]] if f.get("evidence") and os.path.exists(os.path.join(base, f["evidence"])) else []
            key = ("tasarim", "haiku-tasarim", norm(f.get("msg")))
            g = grp(key, "tasarim", "haiku-tasarim", sev, TYPE_TABLE["haiku-tasarim"][1], f.get("msg", ""), [])
            g.add(f.get("url"), sev, ev)

    has_design = bool(designs)
    for c in spell.get("candidates") or []:
        word = str(c.get("word", ""))
        rule = c.get("rule", "sozlukte-yok")
        v = verdicts_url.get((c.get("url"), word.lower()))
        verdict = v.get("verdict") if v else None
        if verdict is None:
            vs = verdicts_word.get(word.lower())
            if vs and "hata" not in vs and all(x in ("ozel-isim", "dogru") for x in vs):
                verdict = vs[0]
        if verdict in ("ozel-isim", "dogru"):
            continue
        label, sev = SPELL_RULES.get(rule, SPELL_RULES["sozlukte-yok"])
        unverified = rule == "sozlukte-yok" and verdict != "hata"
        if unverified:
            sev = "ORTA"
        sugg = (v or {}).get("suggestion") or c.get("suggestion") or ""
        g = grp(("yazim", rule, word.lower()), "yazim", rule, sev,
                f"Yazım: \"{word}\"" + (" (doğrulanmadı)" if unverified else ""),
                f"{label}: \"{word}\"" + (f" → \"{sugg}\"" if sugg else "") + (" — otomatik sözlük bulamadı, doğrulanmadı" if unverified else ""),
                [c.get("context", "")])
        g.extra.update({"word": word, "suggestion": sugg, "unverified": unverified})
        g.add(c.get("url"), sev)
        also = c.get("also_on") or []
        if isinstance(also, int):  # spell_check yalnizca diger sayfa sayisini verir
            g.extra["also_on"] = g.extra.get("also_on", 0) + also
        else:
            for u in also:
                g.add(u, sev)

    ordered = sorted(groups.values(), key=lambda g: (SEV_ORDER.get(g.sev, 9), g.category, -len(g.urls)))
    sl = slug(name)
    findings = []
    for i, g in enumerate(ordered, 1):
        findings.append({
            "id": f"{sl}-{i:02d}", "sev": g.sev, "category": g.category, "type": g.type, "title": g.title,
            "msg": g.msg, "urls": g.urls, "count": len(g.urls), "evidence": g.evidence,
            "detail": [x for x in g.detail if x] if isinstance(g.detail, list) else [g.detail],
            **({"word": g.extra["word"], "suggestion": g.extra["suggestion"], "unverified": g.extra["unverified"]} if g.extra else {}),
        })
    return findings


def where_text(urls):
    urls = urls or []
    s = ", ".join(urls[:5])
    if len(urls) > 5:
        s += f" ve {len(urls) - 5} sayfa daha"
    return s


def make_actions(findings):
    actions = []
    spell = [f for f in findings if f["category"] == "yazim"]
    for f in findings:
        if f["category"] == "yazim":
            continue
        tmpl = TYPE_TABLE.get(f["type"], (0, 0, "Sorunu gider: {msg}", "Yazılımcı", 0))
        off = (f["detail"][0] if f.get("detail") else "") or f["msg"]
        what = tmpl[2].format(off=str(off)[:120], msg=str(f["msg"])[:160])
        actions.append({"priority": SEV_LABEL.get(f["sev"], "Orta"), "what": what, "where": where_text(f["urls"]),
                        "who": tmpl[3], "finding_ids": [f["id"]], "_o": SEV_ORDER.get(f["sev"], 9)})
    if spell:
        sev = min(spell, key=lambda f: SEV_ORDER.get(f["sev"], 9))["sev"]
        pairs = [f'"{f["word"]}"' + (f' → "{f["suggestion"]}"' if f.get("suggestion") else "") for f in spell[:8]]
        more = f" (+{len(spell) - 8} kelime daha)" if len(spell) > 8 else ""
        urls = []
        for f in spell:
            for u in f["urls"]:
                if u not in urls:
                    urls.append(u)
        actions.append({"priority": SEV_LABEL.get(sev, "Orta"), "what": "Yazım hatalarını düzelt: " + ", ".join(pairs) + more,
                        "where": where_text(urls), "who": "İçerik", "finding_ids": [f["id"] for f in spell],
                        "_o": SEV_ORDER.get(sev, 9)})
    actions.sort(key=lambda a: a["_o"])
    for a in actions:
        a.pop("_o")
    if not actions:
        actions = [{"priority": "Bilgi", "what": "Sorun bulunmadı — ölçümleri izlemeye devam et", "where": "", "who": "Yazılımcı", "finding_ids": []}]
    return actions


def site_metrics(rows):
    m = [r.get("metrics") or {} for r in rows]
    col = lambda k: [x.get(k) for x in m if isinstance(x.get(k), (int, float))]
    lcp, cls, ttfb, kb = col("lcp_ms"), col("cls"), col("ttfb_ms"), col("weight_kb")
    return {
        "pages_checked": len(rows),
        "lcp_p75_ms": percentile(lcp, .75),
        "lcp_poor_pages": sum(1 for x in lcp if x > 4000),
        "cls_max": max(cls) if cls else None,
        "cls_poor_pages": sum(1 for x in cls if x > 0.25),
        "ttfb_p75_ms": percentile(ttfb, .75),
        "avg_weight_kb": round(sum(kb) / len(kb), 1) if kb else None,
        "console_error_pages": sum(1 for r in rows if r.get("console_errors")),
        "pages_with_issues": sum(1 for r in rows if r.get("issues")),
    }


def merge(d: str) -> dict:
    audit = read_jsonl(os.path.join(d, "audit.jsonl"))
    summary = read_json(os.path.join(d, "audit-summary.json"), {}) or {}
    spell = read_json(os.path.join(d, "spell.json"), {}) or {}
    selection = read_json(os.path.join(d, "selection.json"), {}) or {}
    design_files = sorted(glob.glob(os.path.join(d, "design-*.json")))
    designs_all = [x for x in (read_json(p, {}) for p in design_files) if isinstance(x, dict)]

    names = []
    for src in (selection.get("sites"), summary.get("sites"), spell.get("sites")):
        for n in (src or {}):
            if n not in names:
                names.append(n)
    for r in audit:
        if r.get("site") and r["site"] not in names:
            names.append(r["site"])
    for dd in designs_all:
        for n in dd.get("sites") or {}:
            if n not in names:
                names.append(n)

    blocked = summary.get("status") == "blocked" or bool(summary.get("blocked_reason"))
    out_sites, tot = {}, {"KRITIK": 0, "YUKSEK": 0, "ORTA": 0}
    for n in names:
        rows = [r for r in audit if r.get("site") == n]
        designs = [dd["sites"][n] for dd in designs_all if n in (dd.get("sites") or {})]
        sel = (selection.get("sites") or {}).get(n, {})
        findings = build_site(n, rows, sel, (spell.get("sites") or {}).get(n, {}), designs, d)
        counts = {k: sum(1 for f in findings if f["sev"] == k) for k in SEV_ORDER}
        for k in tot:
            tot[k] += counts[k]
        met = site_metrics(rows)
        dist = sel.get("distribution")
        if not dist:
            dist = {}
            for r in rows:
                dist[r.get("type", "?")] = dist.get(r.get("type", "?"), 0) + 1
        out_sites[n] = {"base": sel.get("base", ""), "pages_checked": met["pages_checked"], "distribution": dist,
                        "metrics": met, "findings": findings, "actions": make_actions(findings), "counts": counts,
                        "browser_checked": [b for dd in designs for b in dd.get("browser_checked") or []]}
        st = (summary.get("sites") or {}).get(n, {})
        if st:
            out_sites[n]["planned"] = st.get("planned")
            out_sites[n]["stopped"] = st.get("stopped")
    return {
        "status": "blocked" if blocked else "ok",
        "date": selection.get("date") or dt.date.today().isoformat(),
        "dir": os.path.abspath(d),
        "blocked_reason": summary.get("blocked_reason"),
        "sites": out_sites,
        "totals": {**tot, "pages_checked": sum(s["pages_checked"] for s in out_sites.values()),
                   "findings": sum(len(s["findings"]) for s in out_sites.values()), "sites": len(out_sites)},
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Site denetim bulgularını birleştirir (findings.json).")
    ap.add_argument("--dir", required=True)
    ap.add_argument("--out")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if not os.path.isdir(a.dir):
        res = {"status": "error", "error": f"klasör yok: {a.dir}"}
        print(json.dumps(res, ensure_ascii=False) if a.json else res["error"])
        return 2
    res = merge(a.dir)
    out = a.out or os.path.join(a.dir, "findings.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    summ = {"status": res["status"], "out": out, "sites": res["totals"]["sites"], "findings": res["totals"]["findings"],
            "totals": res["totals"]}
    if a.json:
        print(json.dumps(summ, ensure_ascii=False))
    else:
        print(f"{res['status']}: {summ['sites']} site, {summ['findings']} bulgu -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
