#!/usr/bin/env python3
"""image-gen code mode: render an HTML/CSS/SVG template to PNG at a social/OG preset size.

Engines: playwright (default, needs `pip install playwright` + `python -m playwright install chromium`)
or pillow (simple text card fallback, needs `pip install pillow`). Both are imported lazily.

Usage:
  python render_image.py --list-presets [--json]
  python render_image.py --template templates/social-card.toon --vars vars.toon --preset square --out outputs/x.png [--scale 2] [--json]
  python render_image.py --html page.html --preset og --out outputs/og.png
  python render_image.py --engine pillow --vars vars.toon --preset square --out outputs/card.png
  python render_image.py --selftest [--json]
Placeholders are {{name}}; vars (.toon or .json) keys fill them. Unfilled placeholders are an error.
"""
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

PRESETS = {
    "square": (1080, 1080, "Instagram / LinkedIn feed 1:1"),
    "portrait": (1080, 1350, "Instagram feed 4:5"),
    "story": (1080, 1920, "Stories / Reels / TikTok cover 9:16"),
    "og": (1200, 630, "Open Graph link preview"),
    "github_social": (1280, 640, "GitHub repository social preview 2:1"),
    "banner": (1500, 500, "X/Twitter header"),
    "thumb": (1280, 720, "YouTube thumbnail 16:9"),
    "poster": (1080, 1528, "Editable poster / A-series print ratio"),
    "icon": (512, 512, "App icon / favicon source"),
}
DEFAULT_TOKENS = {
    "bg": "#f9fafb", "ink": "#111827", "accent": "#2563eb", "muted": "#6b7280",
    "font_head": "'Geist', system-ui, sans-serif", "font_body": "'Geist', system-ui, sans-serif",
}
PH = re.compile(r"\{\{\s*([A-Za-z0-9_]+)\s*\}\}")


def _toon():
    """Import the stdlib TOON codec. Lookup order: this skill's scripts/, the sibling
    welcome skill (scripts/_toon.py, always installed), then a parent kit's tools/_toon.py."""
    import importlib.util
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    cands = [os.path.join(here, "_toon.py"),
             os.path.join(os.path.dirname(os.path.dirname(here)), "welcome", "scripts", "_toon.py")]
    d = here
    for _ in range(8):
        cands.append(os.path.join(d, "tools", "_toon.py"))
        d = os.path.dirname(d)
    for cand in cands:
        if os.path.isfile(cand):
            spec = importlib.util.spec_from_file_location("_toon", cand)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise RuntimeError("TOON codec not found: install the welcome skill next to this one.")


def read_data(path):
    """Read a .toon or .json file into Python data."""
    text = Path(path).read_text(encoding="utf-8")
    return _toon().loads(text) if str(path).endswith(".toon") else json.loads(text)


def load_template(path):
    """Return HTML from a .toon template (its html field) or a plain .html file."""
    if str(path).endswith(".toon"):
        data = read_data(path)
        if not isinstance(data, dict) or not data.get("html"):
            raise ValueError(f"{path}: .toon template has no html field")
        return data["html"]
    return Path(path).read_text(encoding="utf-8")


def resolve_size(preset=None, width=None, height=None):
    if width and height:
        return int(width), int(height)
    if preset not in PRESETS:
        raise ValueError(f"unknown preset {preset!r}; known: {', '.join(PRESETS)}")
    w, h, _ = PRESETS[preset]
    return w, h


def fill(template, values):
    """Replace {{key}} placeholders; return (html, missing_keys)."""
    merged = {**DEFAULT_TOKENS, **(values or {})}
    missing = sorted({m for m in PH.findall(template) if m not in merged})
    out = PH.sub(lambda m: str(merged.get(m.group(1), m.group(0))), template)
    return out, missing


def wrap(text, max_chars):
    """Greedy word wrap used by the pillow engine."""
    lines, cur = [], ""
    for word in str(text).split():
        if cur and len(cur) + 1 + len(word) > max_chars:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    if cur:
        lines.append(cur)
    return lines


def render_playwright(html, size, out, scale=1, selector=None, preset=None):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise RuntimeError("playwright not installed: pip install playwright && python -m playwright install chromium") from e
    with tempfile.TemporaryDirectory() as t:
        page_path = Path(t) / "page.html"
        page_path.write_text(html, encoding="utf-8")
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": size[0], "height": size[1]}, device_scale_factor=scale)
            pg.goto(page_path.as_uri())
            if preset:
                pg.evaluate("p => { document.documentElement.dataset.preset = p; }", preset)
            pg.evaluate("() => document.fonts ? document.fonts.ready : null")
            pg.wait_for_timeout(150)
            (pg.locator(selector) if selector else pg).screenshot(path=str(out))
            b.close()


def render_pillow(values, size, out, scale=1):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as e:
        raise RuntimeError("Pillow not installed: pip install pillow") from e
    v = {**DEFAULT_TOKENS, **(values or {})}
    w, h = size[0] * scale, size[1] * scale
    img = Image.new("RGB", (w, h), v["bg"])
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 16 * scale, h], fill=v["accent"])

    def font(px):
        for name in ("arialbd.ttf", "DejaVuSans-Bold.ttf", "Arial.ttf"):
            try:
                return ImageFont.truetype(name, px)
            except OSError:
                continue
        return ImageFont.load_default()

    pad, y = 72 * scale, int(h * 0.30)
    title_px = int(min(w, h) * 0.085)
    for line in wrap(v.get("headline") or v.get("title", ""), max(8, int(w / (title_px * 0.55)))):
        d.text((pad, y), line, fill=v["ink"], font=font(title_px))
        y += int(title_px * 1.15)
    sub_px = int(title_px * 0.42)
    y += sub_px
    for line in wrap(v.get("support") or v.get("subtitle", ""), max(12, int(w / (sub_px * 0.55)))):
        d.text((pad, y), line, fill=v["muted"], font=font(sub_px))
        y += int(sub_px * 1.35)
    img.save(out)


def selftest():
    checks = {}
    checks["preset_square"] = resolve_size("square") == (1080, 1080)
    checks["preset_custom"] = resolve_size(None, 800, 418) == (800, 418)
    try:
        resolve_size("nope")
        checks["preset_unknown"] = False
    except ValueError:
        checks["preset_unknown"] = True
    html, missing = fill("<h1>{{headline}}</h1><b style='color:{{accent}}'>{{cta}}</b>", {"headline": "Hi"})
    checks["fill"] = "<h1>Hi</h1>" in html and DEFAULT_TOKENS["accent"] in html
    checks["missing"] = missing == ["cta"]
    checks["wrap"] = wrap("one two three four", 9) == ["one two", "three", "four"]
    tpl = Path(__file__).resolve().parents[1] / "templates"
    for name in ("social-card.toon", "og-image.toon"):
        f = tpl / name
        checks[f"template_{name}"] = f.exists() and bool(PH.findall(load_template(f)))
    ok = all(checks.values())
    return {"status": "ok" if ok else "fail", "selftest": True, "checks": checks}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--template", help=".toon template (html field) or .html with {{placeholders}}")
    ap.add_argument("--html", help="ready HTML file (no placeholder filling)")
    ap.add_argument("--vars", help=".toon or .json file with placeholder values and token overrides")
    ap.add_argument("--preset", default="square", help="size preset (see --list-presets)")
    ap.add_argument("--width", type=int)
    ap.add_argument("--height", type=int)
    ap.add_argument("--scale", type=int, default=1, help="device scale factor (2 = retina)")
    ap.add_argument("--selector", help="screenshot only this CSS selector")
    ap.add_argument("--engine", choices=("playwright", "pillow"), default="playwright")
    ap.add_argument("--out", help="output PNG path")
    ap.add_argument("--list-presets", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true", help="offline logic test, no rendering")
    a = ap.parse_args(argv)

    if a.selftest:
        res = selftest()
    elif a.list_presets:
        res = {"status": "ok", "presets": {k: {"width": w, "height": h, "use": u} for k, (w, h, u) in PRESETS.items()}}
    else:
        try:
            if not a.out:
                raise ValueError("--out is required")
            size = resolve_size(a.preset, a.width, a.height)
            values = read_data(a.vars) if a.vars else {}
            out = Path(a.out)
            out.parent.mkdir(parents=True, exist_ok=True)
            if a.engine == "pillow":
                render_pillow(values, size, out, a.scale)
            else:
                src = a.template or a.html
                if not src:
                    raise ValueError("--template or --html is required for the playwright engine")
                html = load_template(src)
                if a.template:
                    html, missing = fill(html, values)
                    if missing:
                        raise ValueError(f"unfilled placeholders: {', '.join(missing)}")
                render_playwright(html, size, out, a.scale, a.selector, a.preset)
            res = {"status": "ok", "out": str(out), "engine": a.engine,
                   "width": size[0] * a.scale, "height": size[1] * a.scale}
        except (ValueError, RuntimeError, OSError, json.JSONDecodeError) as e:
            res = {"status": "error", "error": str(e)}
    if a.json or a.selftest:
        print(json.dumps(res, indent=2))
    elif res["status"] == "ok":
        print(res.get("out") or "\n".join(f"{k}: {v['width']}x{v['height']}" for k, v in res.get("presets", {}).items()) or "ok")
    else:
        print(res.get("error", res), file=sys.stderr)
    return 0 if res["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
