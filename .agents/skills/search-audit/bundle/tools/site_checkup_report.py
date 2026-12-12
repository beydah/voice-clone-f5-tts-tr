#!/usr/bin/env python3
"""site_checkup_report: findings.json -> tek dosyalik HTML slayt destesi (Claude Artifact icin).

Kullanim:
  python .agents/tools/site_checkup_report.py --findings <findings.json> --out <file.html>
         [--title ilkay/site-check-up/YYMMDD] [--max-mb 14] [--json]
Tasarim: 01_Brain/artifacts/ilkay_global-yde_search-audit.artifact.html ile ayni.
Gorseller Pillow ile kucultulup base64 JPEG olarak gomulur.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import html
import io
import json
import os
import re
import sys

MONTHS = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
SEV_BADGE = {"KRITIK": ("b-ro", "Kritik"), "YUKSEK": ("b-am", "Yüksek"), "ORTA": ("b-bl", "Orta")}
PRIO_BADGE = {"Kritik": "b-ro", "Yüksek": "b-am", "Orta": "b-bl", "Bilgi": "b-em"}
CAT_LABEL = {"sayfa": "Sayfa", "tasarim": "Tasarım", "islev": "İşlev", "console": "Konsol", "performans": "Performans", "yazim": "Yazım"}
LEVELS = [(55, 1.0), (45, 0.75), (35, 0.55)]  # (jpeg kalitesi, olcek)
MAX_FIG = 12  # site basina en fazla gorsel

CSS = """
:root{--bg:#f9fafb;--card:#ffffff;--line:#e5e7eb;--line2:#f3f4f6;--ink:#111827;--ink2:#374151;--mute:#6b7280;--faint:#9ca3af;
--blue:#3b82f6;--blue-s:#eff6ff;--blue-d:#1d4ed8;--blue-m:#bfdbfe;--em:#10b981;--em-s:#ecfdf5;--em-d:#047857;--em-m:#a7f3d0;
--am:#f59e0b;--am-s:#fffbeb;--am-d:#b45309;--am-m:#fde68a;--ro:#f43f5e;--ro-s:#fff1f2;--ro-d:#be123c;--ro-m:#fecdd3;--shadow:rgba(17,24,39,.05);
--sans:"Geist",ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;--mono:"Geist Mono",ui-monospace,"Cascadia Mono",Consolas,monospace;color-scheme:light}
*{box-sizing:border-box}html,body{height:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 var(--sans);-webkit-font-smoothing:antialiased}
.deck{height:100%;display:flex;flex-direction:column}.stage{flex:1;min-height:0;position:relative;overflow:hidden}
.slide{position:absolute;inset:0;overflow-y:auto;padding:28px max(16px,4vw) 24px;opacity:0;visibility:hidden;transform:translateY(8px);transition:opacity .35s ease,transform .35s ease,visibility 0s .35s}
.slide.on{opacity:1;visibility:visible;transform:none;transition:opacity .35s ease,transform .35s ease}
.wrap{max-width:1180px;margin:0 auto;display:flex;flex-direction:column;gap:18px}
.eyebrow{font:500 12px/1.3 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--mute);display:flex;gap:10px;align-items:center}
.eyebrow .dot{width:6px;height:6px;border-radius:50%;background:var(--blue);flex:none}
h1,h2{margin:0;text-wrap:balance;letter-spacing:-.02em}h2{font-size:clamp(22px,2.6vw,32px);line-height:1.15;font-weight:650}
.lede{font-size:clamp(15px,1.3vw,18px);color:var(--ink2);max-width:72ch;margin:0}
.muted{color:var(--mute)}.small{font-size:12.5px}.num{font-variant-numeric:tabular-nums}
.grid{display:grid;gap:14px}.grid>*{min-width:0}.g2{grid-template-columns:repeat(2,minmax(0,1fr))}.g3{grid-template-columns:repeat(3,minmax(0,1fr))}
.g-5-7{grid-template-columns:5fr 7fr}.g6{grid-template-columns:repeat(6,minmax(0,1fr))}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px;box-shadow:0 1px 2px var(--shadow);min-width:0}
.card h3{margin:0 0 6px;font-size:14px;font-weight:600}
.badge{display:inline-flex;align-items:center;gap:5px;font:500 11.5px/1 var(--sans);padding:4px 7px;border-radius:6px;white-space:nowrap}
.b-em{background:var(--em-s);color:var(--em-d)}.b-ro{background:var(--ro-s);color:var(--ro-d)}.b-am{background:var(--am-s);color:var(--am-d)}
.b-bl{background:var(--blue-s);color:var(--blue-d)}.b-gr{background:var(--line2);color:var(--ink2)}
.row{display:flex;gap:12px;align-items:center;flex-wrap:wrap}.between{justify-content:space-between}
.list{list-style:none;margin:0;padding:0;display:flex;flex-direction:column}
.list li{display:flex;gap:10px;align-items:flex-start;justify-content:space-between;padding:9px 0;border-top:1px solid var(--line2);font-size:13.5px}
.list li:first-child{border-top:0}
.bl{display:flex;flex-direction:column;gap:6px}.bl-bar{position:relative;height:24px;border-radius:5px;overflow:hidden;display:flex;align-items:center;padding:0 8px;background:var(--line2);font-size:12.5px}
.bl-bar i{position:absolute;inset:0 auto 0 0;background:var(--blue-m);border-radius:5px}.bl-bar span{position:relative;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
table.t{width:100%;border-collapse:collapse;font-size:13px}
table.t th{text-align:left;font:500 11.5px var(--mono);text-transform:uppercase;letter-spacing:.04em;color:var(--mute);padding:8px 10px;border-bottom:1px solid var(--line)}
table.t td{padding:8px 10px;border-top:1px solid var(--line2);vertical-align:top}table.t td:first-child{font-weight:600;color:var(--ink2)}
table.t td.r,table.t th.r{text-align:right;font-variant-numeric:tabular-nums}.tw{overflow-x:auto}
.cover-wrap{min-height:100%;justify-content:center;gap:22px}.cover-h{font-size:clamp(38px,7vw,84px);line-height:1;letter-spacing:-.035em;font-weight:700}
.big{font:700 clamp(30px,4vw,48px)/1 var(--sans);letter-spacing:-.03em;font-variant-numeric:tabular-nums}
.score{display:flex;flex-direction:column;gap:6px}.score .k{font:500 11.5px var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--mute)}
.score .v{font:700 28px/1 var(--sans);font-variant-numeric:tabular-nums;letter-spacing:-.02em}.score .v small{font-size:13px;color:var(--faint);font-weight:500}
.score .vs{font-size:12px;color:var(--mute)}.s-hi{color:var(--em-d)}.s-mid{color:var(--am-d)}.s-lo{color:var(--ro-d)}.s-na{color:var(--ink2)}
.meter{height:6px;border-radius:3px;background:var(--line2);overflow:hidden}.meter i{display:block;height:100%;border-radius:3px}
.fl{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:10px}
.fl li{border-top:1px solid var(--line2);padding-top:10px;font-size:13.5px;display:flex;flex-direction:column;gap:4px}.fl li:first-child{border-top:0;padding-top:0}
.fl .urls{font:12px var(--mono);color:var(--mute);word-break:break-all}.fl a,.cap a{color:var(--blue-d);text-decoration:none}.fl a:hover,.cap a:hover{text-decoration:underline}
.figs{display:flex;flex-wrap:wrap;gap:12px;align-items:flex-start}
.fig{margin:0;border:1px solid var(--line);border-radius:10px;overflow:hidden;background:var(--card);max-width:100%}
.fig.d{width:min(360px,100%)}.fig.m{width:min(150px,100%)}.fig img{display:block;width:100%;height:auto;background:var(--line2)}
.cap{padding:7px 9px;font-size:11.5px;color:var(--ink2);overflow-wrap:anywhere}
.steps{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:8px;counter-reset:s}
.steps li{counter-increment:s;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px;display:grid;grid-template-columns:28px 1fr;gap:4px 10px;font-size:13.5px;min-width:0}
.steps li::before{content:counter(s);font:600 12px/24px var(--mono);width:24px;height:24px;text-align:center;border-radius:6px;background:var(--blue-s);color:var(--blue-d);grid-row:span 2}
.steps .meta{display:flex;gap:6px;flex-wrap:wrap;align-items:center}.steps .wh{font:12px var(--mono);color:var(--mute);word-break:break-all}
.ban{background:var(--ro-s);border:1px solid var(--ro-m);color:var(--ro-d);border-radius:10px;padding:12px 16px;font-size:14px}
.ok{background:var(--em-s);border:1px solid var(--em-m);color:var(--em-d);border-radius:10px;padding:12px 16px;font-size:14px}
.pc{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:6px;font-size:13.5px}.pc li{padding-left:14px;position:relative}.pc li::before{content:"•";position:absolute;left:0;color:var(--mute)}
.nav{flex:none;border-top:1px solid var(--line);background:var(--card);padding:10px max(16px,4vw) calc(10px + env(safe-area-inset-bottom,0px));display:flex;align-items:center;gap:14px}
.navbtn{border:1px solid var(--line);background:var(--card);border-radius:7px;height:32px;min-width:32px;padding:0 10px;cursor:pointer;font:500 13px var(--sans);color:var(--ink2)}.navbtn:hover{background:var(--line2)}
.pips{display:flex;gap:4px;flex:1;min-width:0}.pip{flex:1;height:6px;border-radius:3px;border:0;background:var(--line);cursor:pointer;padding:0;max-width:64px}
.pip.done{background:var(--blue-m)}.pip.on{background:var(--blue)}.navbtn:focus-visible,.pip:focus-visible{outline:2px solid var(--blue);outline-offset:2px}
.count{font:500 12px var(--mono);color:var(--mute);white-space:nowrap}.brand{font:600 13px var(--sans);white-space:nowrap}
@media (max-width:980px){.g6{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media (max-width:860px){.g3{grid-template-columns:repeat(2,minmax(0,1fr))}.g2,.g-5-7{grid-template-columns:1fr}.brand{display:none}}
@media (max-width:600px){.g3,.g6{grid-template-columns:repeat(2,minmax(0,1fr))}.pips{display:none}.nav{justify-content:space-between}.fig.d{width:100%}}
@media (prefers-reduced-motion:reduce){.slide,.slide.on{transition:none}}
"""

JS = """
(function(){var S=[].slice.call(document.querySelectorAll('.slide')),P=document.getElementById('pips'),C=document.getElementById('count'),i=0;
S.forEach(function(s,k){var b=document.createElement('button');b.className='pip';b.title=s.getAttribute('data-title')||'';b.setAttribute('aria-label',b.title);b.onclick=function(){go(k)};P.appendChild(b)});
function go(n){i=Math.max(0,Math.min(S.length-1,n));S.forEach(function(s,k){s.classList.toggle('on',k===i);if(k===i)s.scrollTop=0});
[].slice.call(P.children).forEach(function(b,k){b.className='pip'+(k<i?' done':'')+(k===i?' on':'')});C.textContent=(i+1)+' / '+S.length;
try{history.replaceState(null,'','#'+(i+1))}catch(e){}}
document.getElementById('prev').onclick=function(){go(i-1)};document.getElementById('next').onclick=function(){go(i+1)};
document.addEventListener('keydown',function(e){if(e.key==='ArrowRight'||e.key==='PageDown'){go(i+1)}else if(e.key==='ArrowLeft'||e.key==='PageUp'){go(i-1)}else if(e.key==='Home'){go(0)}else if(e.key==='End'){go(S.length-1)}});
var x0=null;document.addEventListener('touchstart',function(e){x0=e.touches[0].clientX},{passive:true});
document.addEventListener('touchend',function(e){if(x0===null)return;var dx=e.changedTouches[0].clientX-x0;x0=null;if(Math.abs(dx)>60){go(i+(dx<0?1:-1))}});
var h=parseInt((location.hash||'').slice(1),10);go(isNaN(h)?0:h-1)})();
"""

e = html.escape


def fnum(v, nd=0, suffix=""):
    if v is None:
        return "—"
    s = f"{v:,.{nd}f}".replace(",", ".") if nd == 0 else f"{v:.{nd}f}"
    return s + suffix


def link(u):
    u = str(u)
    if re.match(r"^https?://", u, re.I):
        return f'<a href="{e(u, quote=True)}" target="_blank" rel="noopener noreferrer">{e(u)}</a>'
    return e(u)


def urls_html(urls, limit=5):
    h = " · ".join(link(u) for u in urls[:limit])
    if len(urls) > limit:
        h += f" · +{len(urls) - limit} sayfa daha"
    return h


def where_html(w):
    urls = re.findall(r"https?://[^\s,]+", w)
    tail = re.search(r"(ve \d+ sayfa daha)$", w)
    return " · ".join(link(u) for u in urls) + (" · " + e(tail.group(1)) if tail else "") if urls else e(w)


def cwv(value, good, poor):
    """Google Core Web Vitals esikleri -> (css sinifi, etiket)."""
    if value is None:
        return "s-na", "ölçülmedi"
    if value <= good:
        return "s-hi", "iyi"
    if value > poor:
        return "s-lo", "kötü"
    return "s-mid", "geliştirilmeli"


def score_card(label, value_html, cls, note):
    col = {"s-hi": "var(--em)", "s-mid": "var(--am)", "s-lo": "var(--ro)", "s-na": "var(--line)"}[cls]
    return (f'<div class="card score"><span class="k">{e(label)}</span><span class="v {cls}">{value_html}</span>'
            f'<div class="meter"><i style="width:100%;background:{col}"></i></div><span class="vs">{e(note)}</span></div>')


def long_date(iso):
    try:
        d = dt.date.fromisoformat(iso)
        return f"{d.day} {MONTHS[d.month - 1]} {d.year}"
    except Exception:
        return str(iso)


def yymmdd(iso):
    try:
        return dt.date.fromisoformat(iso).strftime("%y%m%d")
    except Exception:
        return dt.date.today().strftime("%y%m%d")


def shrink(path, mobile, quality, scale):
    from PIL import Image
    with Image.open(path) as im:
        im = im.convert("RGB")
        w = int((300 if mobile else 720) * scale)
        if im.width > w:
            im = im.resize((w, max(1, round(im.height * w / im.width))))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=quality, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def collect_figs(data, base):
    """Her site icin (finding, yol) listesi: siddet sirasina gore, MAX_FIG ile sinirli."""
    figs = {}
    for name, s in data["sites"].items():
        lst = []
        for f in s.get("findings", []):
            for p in f.get("evidence", [])[:3]:
                full = os.path.join(base, p)
                if os.path.exists(full) and not any(x[1] == p for x in lst):
                    lst.append((f, p, full))
        figs[name] = lst[:MAX_FIG]
    return figs


def render(data, title, figs, images, notes):
    """images: yol -> data URI (eksikse gorsel dusurulmustur)."""
    sites = data["sites"]
    tot = data.get("totals", {})
    sl = []
    n_sites = len(sites)

    def slide(ttl, body):
        sl.append(f'<section class="slide" data-title="{e(ttl)}"><div class="wrap">{body}</div></section>')

    ban = ""
    if data.get("status") == "blocked":
        ban = f'<div class="ban"><b>Tarama durduruldu.</b> {e(data.get("blocked_reason") or "Site taramayı engelledi")}. Sonuçlar eksik olabilir.</div>'
    slide("Kapak", f"""<div class="eyebrow"><span class="dot"></span>Site check-up · ölçüm · yazım · tasarım</div>
<h1 class="cover-h">Site check-up<br><span style="color:var(--blue-d)">{e(long_date(data.get('date')))}</span></h1>
<p class="lede">{n_sites} site tarandı. Hızı, hataları, yazımı ve görünümü ölçtük; aynı kök nedenden gelen sorunları tek maddede topladık ve her site için yapılacaklar listesi çıkardık.</p>{ban}
<div class="row" style="gap:28px"><div><div class="small muted">Siteler</div><b class="num">{n_sites}</b></div>
<div><div class="small muted">Kontrol edilen sayfa</div><b class="num">{tot.get('pages_checked', 0)}</b></div>
<div><div class="small muted">Kritik</div><b class="num s-lo">{tot.get('KRITIK', 0)}</b></div>
<div><div class="small muted">Yüksek</div><b class="num s-mid">{tot.get('YUKSEK', 0)}</b></div>
<div><div class="small muted">Orta</div><b class="num">{tot.get('ORTA', 0)}</b></div></div>""")

    rows = []
    for name, s in sites.items():
        m, c = s.get("metrics", {}), s.get("counts", {})
        lc, _ = cwv(m.get("lcp_p75_ms"), 2500, 4000)
        cc, _ = cwv(m.get("cls_max"), 0.1, 0.25)
        bad = lambda k, cl: f'<span class="badge {cl}">{c.get(k, 0)}</span>' if c.get(k) else '<span class="muted">0</span>'
        rows.append(f"<tr><td>{e(name)}</td><td class='r'>{s.get('pages_checked', 0)}</td><td class='r'>{bad('KRITIK', 'b-ro')}</td>"
                    f"<td class='r'>{bad('YUKSEK', 'b-am')}</td><td class='r'>{bad('ORTA', 'b-bl')}</td>"
                    f"<td class='r {lc}'>{fnum(m.get('lcp_p75_ms'), 0, ' ms')}</td><td class='r {cc}'>{fnum(m.get('cls_max'), 2)}</td>"
                    f"<td class='r'>{m.get('console_error_pages', 0)}</td></tr>")
    slide("Genel bakış", f"""<div class="eyebrow"><span class="dot"></span>Tek bakışta</div>
<h2>{n_sites} sitede {tot.get('findings', 0)} ayrı sorun bulundu</h2>
<div class="card tw"><table class="t"><thead><tr><th>Site</th><th class="r">Sayfa</th><th class="r">Kritik</th><th class="r">Yüksek</th><th class="r">Orta</th>
<th class="r">LCP p75</th><th class="r">CLS en yüksek</th><th class="r">Konsol hatalı sayfa</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<p class="small muted" style="margin:0">LCP: ana içeriğin görünme süresi (2,5 sn altı iyi, 4 sn üstü kötü). CLS: sayfanın yüklenirken oynama miktarı (0,1 altı iyi, 0,25 üstü kötü). p75: sayfaların %75'i bu süreden hızlı.</p>{ban}""")

    for name, s in sites.items():
        m, c, fl = s.get("metrics", {}), s.get("counts", {}), s.get("findings", [])
        lcls, llab = cwv(m.get("lcp_p75_ms"), 2500, 4000)
        ccls, clab = cwv(m.get("cls_max"), 0.1, 0.25)
        tcls, tlab = cwv(m.get("ttfb_p75_ms"), 800, 1800)
        ecls = "s-hi" if not m.get("console_error_pages") else "s-mid"
        icls = "s-hi" if not m.get("pages_with_issues") else "s-mid"
        cards = "".join([
            score_card("LCP p75", fnum(m.get("lcp_p75_ms"), 0, "<small> ms</small>"), lcls, f"{llab} · kötü sayfa: {m.get('lcp_poor_pages', 0)}"),
            score_card("CLS en yüksek", fnum(m.get("cls_max"), 2), ccls, f"{clab} · kötü sayfa: {m.get('cls_poor_pages', 0)}"),
            score_card("TTFB p75", fnum(m.get("ttfb_p75_ms"), 0, "<small> ms</small>"), tcls, f"sunucu yanıtı · {tlab}"),
            score_card("Ort. ağırlık", fnum(m.get("avg_weight_kb"), 0, "<small> KB</small>"), "s-na", "sayfa başına indirilen veri"),
            score_card("Konsol hatalı", str(m.get("console_error_pages", 0)), ecls, "sayfa sayısı"),
            score_card("Sorunlu sayfa", f"{m.get('pages_with_issues', 0)}<small> / {s.get('pages_checked', 0)}</small>", icls, "ölçümde sorun çıkan"),
        ])
        dist = s.get("distribution") or {}
        mx = max(dist.values()) if dist else 1
        bars = "".join(f'<div class="bl-bar"><i style="width:{round(100 * v / mx)}%"></i><span>{e(k)} · {v}</span></div>' for k, v in sorted(dist.items(), key=lambda x: -x[1]))
        groups = ""
        for sev in ("KRITIK", "YUKSEK", "ORTA"):
            items = [f for f in fl if f["sev"] == sev]
            if not items:
                continue
            cls_, lab = SEV_BADGE[sev]
            li = ""
            for f in items:
                li += (f'<li><div class="row" style="gap:8px"><span class="badge {cls_}">{lab}</span>'
                       f'<span class="badge b-gr">{e(CAT_LABEL.get(f["category"], f["category"]))}</span><b>{e(f["title"])}</b>'
                       f'<span class="muted small num">{f["count"]} sayfada</span></div>'
                       f'<div class="small">{e(f["msg"])}</div><div class="urls">{urls_html(f["urls"])}</div></li>')
            groups += f'<div class="card"><h3>{lab} ({len(items)})</h3><ul class="fl">{li}</ul></div>'
        if not fl:
            groups = '<div class="ok"><b>Sorun bulunmadı.</b> Bu sitede taranan sayfalarda ölçüm eşiklerini aşan bir şey çıkmadı.</div>'
        slide(f"{name} · ölçümler", f"""<div class="eyebrow"><span class="dot"></span>{e(name)} · ölçümler + problemler</div>
<h2>{e(name)}: {sum(c.values()) if c else 0} sorun · {s.get('pages_checked', 0)} sayfa kontrol edildi</h2>
<p class="small muted" style="margin:0">{link(s['base']) if s.get('base') else ''}</p>
<div class="grid g6">{cards}</div>
<div class="grid g-5-7" style="align-items:start"><div class="card"><h3>Sayfa türü dağılımı</h3><div class="bl">{bars or '<span class="muted small">Dağılım yok</span>'}</div></div>
<div style="display:flex;flex-direction:column;gap:14px">{groups}</div></div>""")

        fg = ""
        shown = 0
        for f, p, _full in figs.get(name, []):
            uri = images.get(p)
            if not uri:
                continue
            shown += 1
            mob = "mobil" in os.path.basename(p).lower() or f.get("type", "").endswith("mobil")
            url = f["urls"][0] if f["urls"] else ""
            fg += (f'<figure class="fig {"m" if mob else "d"}"><img src="{uri}" alt="{e(f["title"])}" loading="lazy">'
                   f'<figcaption class="cap"><b>{e(f["title"])}</b><br>{link(url)}</figcaption></figure>')
        evid = (f'<div class="card"><h3>Kanıt görselleri</h3><div class="figs">{fg}</div></div>' if fg else
                '<div class="card"><h3>Kanıt görselleri</h3><p class="small muted" style="margin:0">Bu site için gösterilecek görsel yok.</p></div>')
        acts = "".join(
            f'<li><div class="meta"><span class="badge {PRIO_BADGE.get(a["priority"], "b-gr")}">{e(a["priority"])}</span>'
            f'<span class="badge b-gr">{e(a["who"])}</span></div><div><b>{e(a["what"])}</b>'
            f'{("<div class=wh>" + where_html(a["where"]) + "</div>") if a["where"] else ""}</div></li>'
            for a in s.get("actions", []))
        slide(f"{name} · aksiyonlar", f"""<div class="eyebrow"><span class="dot" style="background:var(--em)"></span>{e(name)} · kanıtlar + aksiyon maddeleri</div>
<h2>{e(name)}: ne yapılmalı?</h2>{evid}<div class="card"><h3>Aksiyon maddeleri</h3><ol class="steps">{acts}</ol></div>""")

    notes_html = "".join(f"<li>{e(n)}</li>" for n in notes)
    slide("Yöntem", f"""<div class="eyebrow"><span class="dot" style="background:var(--em)"></span>Yöntem ve sınırlar</div><h2>Bu rapor nasıl hazırlandı?</h2>
<div class="grid g2"><div class="card"><h3>Sayfalar nasıl seçildi?</h3><ul class="pc"><li>Her siteden 25 sayfa: ana sayfa, kategori, detay, blog ve form gibi sayfa türlerinden dengeli bir örnek.</li><li>Seçim her sitenin site haritasından ve iç bağlantılarından yapıldı; tüm site taranmadı.</li></ul></div>
<div class="card"><h3>Ne ölçüldü?</h3><ul class="pc"><li>Python: hata kodları, boş/stilsiz sayfa, yatay kayma, kırık görsel, filtre, konsol hataları, yükleme süresi, LCP, CLS, TTFB, sayfa ağırlığı, yazım adayları.</li><li>Aynı kök neden (aynı eleman, aynı hata, aynı kelime) birçok sayfada çıksa da tek maddede toplandı.</li></ul></div>
<div class="card"><h3>Kim neye karar verdi?</h3><ul class="pc"><li>Python sayar ve ölçer; kesin sonuçları verir.</li><li>Haiku yapay zekâ ajanları ekran görüntülerine bakıp tasarım yorumu yaptı ve şüpheli kelimelerin gerçekten hata mı yoksa özel isim mi olduğuna karar verdi. Bu yorumlar görüş niteliğindedir.</li></ul></div>
<div class="card"><h3>Sınırlar</h3><ul class="pc"><li>Süreler laboratuvar ölçümüdür (tek bağlantı, tek cihaz). Gerçek kullanıcı (saha) verisiyle farklı çıkabilir.</li><li>25 sayfa sitenin tamamını temsil etmez; sorun görülmemesi sorun olmadığı anlamına gelmez.</li><li>Sözlükte olmayan kelimeler "doğrulanmadı" diye işaretlendi.</li></ul></div></div>
{('<div class="card"><h3>Boyut sınırı notları</h3><ul class="pc">' + notes_html + '</ul></div>') if notes_html else ''}{ban}""")

    # Son slayt: tum sitelerin Kritik/Yuksek aksiyonlari tek sirali listede
    rank = {"Kritik": 0, "Yüksek": 1}
    top = sorted(((rank[a["priority"]], name, a) for name, s in sites.items()
                  for a in s.get("actions", []) if a.get("priority") in rank), key=lambda x: (x[0], x[1]))
    prow = "".join(
        f'<tr><td class="num">{i}</td><td><span class="badge {PRIO_BADGE.get(a["priority"], "b-gr")}">{e(a["priority"])}</span></td>'
        f'<td>{e(name)}</td><td><b>{e(a["what"])}</b></td><td>{e(a["who"])}</td></tr>'
        for i, (_, name, a) in enumerate(top[:15], 1))
    rest = f'<p class="small muted" style="margin:0">ve {len(top) - 15} madde daha — site slaytlarında.</p>' if len(top) > 15 else ""
    slide("Öncelik sırası", f"""<div class="eyebrow"><span class="dot"></span>Öncelik sırası · tüm siteler</div>
<h2>İlk yapılacaklar: {len(top)} kritik / yüksek madde</h2>
<div class="card tw"><table class="t"><thead><tr><th>#</th><th>Öncelik</th><th>Site</th><th>Ne yapılmalı?</th><th>Kim</th></tr></thead>
<tbody>{prow or '<tr><td colspan="5" class="muted">Kritik veya yüksek öncelikli madde yok.</td></tr>'}</tbody></table></div>{rest}""")

    nav_titles = len(sl)
    body = f"""<div class="deck"><main class="stage" id="stage">{''.join(sl)}</main>
<nav class="nav" aria-label="Slayt gezinme"><button class="navbtn" id="prev" aria-label="Önceki">←</button><div class="pips" id="pips"></div>
<span class="count" id="count"></span><span class="brand">{e(title)}</span><button class="navbtn" id="next" aria-label="Sonraki">→</button></nav></div>"""
    doc = (f'<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>{e(title)}</title>'
           '<meta name="viewport" content="width=device-width,initial-scale=1"><link rel="preconnect" href="https://fonts.googleapis.com">'
           '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&family=Geist+Mono:wght@400;500&display=swap">'
           f'<style>{CSS}</style></head><body>{body}<script>{JS}</script></body></html>')
    return doc, nav_titles


def build(data, base, title, max_bytes):
    figs = collect_figs(data, base)
    flat = []  # (sira, yol, mobil)
    sev_rank = {"KRITIK": 0, "YUKSEK": 1, "ORTA": 2}
    seen = set()
    for name, lst in figs.items():
        for f, p, full in lst:
            if p not in seen:
                seen.add(p)
                flat.append((sev_rank.get(f["sev"], 9), p, full))
    flat.sort(key=lambda x: x[0])
    base_doc, slides = render(data, title, figs, {}, [])
    base_bytes = len(base_doc.encode("utf-8"))
    try:
        import PIL  # noqa: F401
        have_pil = True
    except ImportError:
        have_pil = False
    if not have_pil:
        flat = []
    chosen, level_used, dropped = {}, LEVELS[0], []
    for q, sc in LEVELS:
        level_used = (q, sc)
        enc = {}
        for _, p, full in flat:
            try:
                enc[p] = shrink(full, "mobil" in os.path.basename(p).lower(), q, sc)
            except Exception:
                pass
        if base_bytes + sum(len(v) for v in enc.values()) + 200 * len(enc) <= max_bytes:
            chosen, dropped = enc, []
            break
        chosen = enc
    else:
        used, keep = base_bytes, {}
        dropped = []
        for _, p, _f in flat:
            if p in chosen and used + len(chosen[p]) + 200 <= max_bytes:
                keep[p] = chosen[p]
                used += len(chosen[p]) + 200
            else:
                dropped.append(p)
        chosen = keep
    notes = []
    if level_used != LEVELS[0]:
        notes.append(f"Boyut sınırı için görseller küçültüldü (JPEG kalite {level_used[0]}, ölçek %{int(level_used[1] * 100)}).")
    if dropped:
        notes.append(f"Boyut sınırı nedeniyle en düşük önemdeki {len(dropped)} kanıt görseli rapordan çıkarıldı; ham dosyalar denetim klasöründe duruyor.")
    for _ in range(2):  # notlar yer tutar; son hali tekrar olc
        doc, slides = render(data, title, figs, chosen, notes)
        if len(doc.encode("utf-8")) <= max_bytes or not chosen:
            break
        # son care: en dusuk onemli gorseli de cikar
        victim = max(chosen, key=lambda k: next((r for r, p, _ in flat if p == k), 9))
        chosen.pop(victim)
        dropped.append(victim)
    return doc, slides, len(chosen), len(dropped), figs


def main(argv=None):
    ap = argparse.ArgumentParser(description="findings.json -> tek dosyalık HTML rapor.")
    ap.add_argument("--findings", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--title")
    ap.add_argument("--max-mb", type=float, default=14)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        with open(a.findings, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as ex:
        r = {"status": "error", "error": str(ex)}
        print(json.dumps(r, ensure_ascii=False) if a.json else r["error"])
        return 2
    title = a.title or f"ilkay/site-check-up/{yymmdd(data.get('date', ''))}"
    base = data.get("dir") or os.path.dirname(os.path.abspath(a.findings))
    doc, slides, n_img, n_drop, _ = build(data, base, title, int(a.max_mb * 1024 * 1024))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(doc)
    res = {"status": "ok", "out": a.out, "bytes": len(doc.encode("utf-8")), "slides": slides,
           "images_embedded": n_img, "images_dropped": n_drop}
    print(json.dumps(res, ensure_ascii=False) if a.json else f"ok: {slides} slayt, {n_img} görsel -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
