"""Check finished images: real size, weight, transparency and margins (--files), or a declared byte budget (--input).

  python asset_budget.py --files a.png b.png --expect-size 1080x1350 --limit-kb 1024 --sheet sheet.png --json
  python asset_budget.py --files cutout.png --require-alpha --json
The checks and the preview sheet follow the idea of asset_report.py / build_preview_sheet.py in
gamedev-skills/awesome-gamedev-agent-skills (Apache-2.0); written anew here.
"""
import argparse
import json
from pathlib import Path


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


def calculate(data):
    return sorted(k for k,v in data["bytes"].items() if v > data["limit"])


def inspect(path, size=None, alpha=False, limit_kb=None):
    """Measure one file; every broken expectation becomes a line in `problems`."""
    from PIL import Image
    row = {"path": str(path), "problems": []}
    if not Path(path).is_file():
        return {**row, "problems": ["file is missing"]}
    try:
        with Image.open(path) as im:
            im.load()
            rgba = im.convert("RGBA")
            row.update(format=im.format, width=im.width, height=im.height)
    except OSError as error:
        return {**row, "problems": [f"not a readable image: {error}"]}
    kb = Path(path).stat().st_size / 1024
    mask = rgba.getchannel("A")
    low, box = mask.getextrema()[0], mask.getbbox()
    row.update(kb=round(kb, 1), transparent=low < 255, content_box=list(box or (0, 0, 0, 0)))
    problems = row["problems"]
    if size and (row["width"], row["height"]) != size:
        problems.append(f"is {row['width']}x{row['height']}, expected {size[0]}x{size[1]}")
    if limit_kb and kb > limit_kb:
        problems.append(f"{kb:.0f} KB is over the {limit_kb:g} KB budget")
    if alpha:
        if low == 255:
            problems.append("no transparent pixel, the picture is fully opaque (a drawn checkerboard is not transparency)")
        elif not box:
            problems.append("completely empty")
        elif box[0] == 0 or box[1] == 0 or box[2] == row["width"] or box[3] == row["height"]:
            problems.append("the subject touches the edge: it is probably cropped, leave a clear margin")
    elif max(b - a for a, b in rgba.convert("RGB").resize((32, 32)).getextrema()) < 4:
        problems.append("one flat colour: the picture looks empty")
    return row


def sheet(paths, out, cell=270):
    """All images side by side at phone-feed width on a checkerboard: the view in which a set falls apart or holds together."""
    from PIL import Image, ImageDraw
    pics = []
    for p in paths:
        with Image.open(p) as im:
            im = im.convert("RGBA")
            pics.append(im.resize((cell, max(1, round(im.height * cell / im.width))), Image.LANCZOS))
    cols, gap = min(5, len(pics)), 16
    rows = [pics[i:i + cols] for i in range(0, len(pics), cols)]
    canvas = Image.new("RGB", (cols * (cell + gap) + gap, sum(max(p.height for p in r) + gap for r in rows) + gap), "#808080")
    y = gap
    for r in rows:
        for i, p in enumerate(r):
            back = Image.new("RGBA", p.size, "#ffffff")
            draw = ImageDraw.Draw(back)
            for ty in range(0, p.height, 15):
                for tx in range(15 * (ty // 15 % 2), p.width, 30):
                    draw.rectangle((tx, ty, tx + 14, ty + 14), fill="#d0d0d0")
            back.alpha_composite(p)
            canvas.paste(back.convert("RGB"), (gap + i * (cell + gap), y))
        y += max(p.height for p in r) + gap
    canvas.save(out)
    return str(out)


def check_files(args):
    size = None
    if args.expect_size:
        size = tuple(int(v) for v in args.expect_size.lower().split("x"))
        if len(size) != 2:
            raise ValueError("--expect-size looks like 1080x1350")
    rows = [inspect(p, size, args.require_alpha, args.limit_kb) for p in args.files]
    result = {"status": "fail" if any(r["problems"] for r in rows) else "ok", "files": rows}
    seen = [r["path"] for r in rows if "width" in r]
    if args.sheet and seen:
        result["sheet"] = sheet(seen, args.sheet)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--input", type=Path)
    group.add_argument("--files", nargs="+", help="measure real image files (needs Pillow)")
    group.add_argument("--selftest", action="store_true")
    parser.add_argument("--expect-size", help="WIDTHxHEIGHT")
    parser.add_argument("--require-alpha", action="store_true", help="cut-outs: real transparency and a clear margin")
    parser.add_argument("--limit-kb", type=float)
    parser.add_argument("--sheet", help="write all images side by side at 270 px width")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        if args.files:
            result = check_files(args)
            print(json.dumps(result))
            return 0 if result["status"] == "ok" else 1
        data = {"limit":500,"bytes":{"cover":450,"detail":650}} if args.selftest else read_data(args.input)
        result = calculate(data)
        if args.selftest and result != ["detail"]:
            raise ValueError("Unexpected result")
        print(json.dumps(dict(status="ok", result=result)))
    except (ValueError, TypeError, KeyError, OSError, RuntimeError, OverflowError, ImportError) as error:
        print(json.dumps(dict(status="fail", error=str(error))))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
