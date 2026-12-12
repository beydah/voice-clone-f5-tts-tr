#!/usr/bin/env python3
"""Build a content brief from keywords and sources.

Fills templates/content-brief.md (or a built-in fallback) with the title,
the key1-key5 keyword model and a source table. Prints the brief to stdout
inside the JSON result; writes a file only with --write.

Usage:
  python brief_builder.py --title "My topic" --keyword "main kw" --keyword "second" \
      --source "https://example.com/doc|claim it supports" --json
  python brief_builder.py --title "My topic" --keyword "kw" --write brief.md --json
  python brief_builder.py --selftest --json
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

FALLBACK = """# Content brief: {title}

## Keyword model

{keywords}

## Sources

{sources}
"""


def load_template():
    path = Path(__file__).resolve().parent.parent / "templates" / "content-brief.md"
    if path.is_file():
        return path.read_text(encoding="utf-8"), str(path)
    return None, None


def build(title, keywords, sources):
    kw_rows = []
    for i in range(5):
        kw = keywords[i] if i < len(keywords) else ""
        kw_rows.append((f"key{i + 1}", kw))
    src_rows = []
    for s in sources:
        url, _, claim = s.partition("|")
        src_rows.append((url.strip(), claim.strip()))
    template, tpath = load_template()
    if template:
        out = template.replace("{{title}}", title)
        for slot, kw in kw_rows:
            # fill the first placeholder in the matching keyword table row
            marker = f"| {slot} | "
            idx = out.find(marker)
            if idx >= 0 and kw:
                end = out.find(" |", idx + len(marker))
                out = out[:idx + len(marker)] + kw + out[end:]
        if src_rows:
            first = "| 1 | {{url_or_document}} | {{claim}} | {{YYYY-MM-DD}} |"
            rows = "\n".join(
                f"| {n} | {u} | {c} |  |" for n, (u, c) in enumerate(src_rows, 1)
            )
            out = out.replace(first, rows)
        return out, tpath
    kws = "\n".join(f"- {s}: {k or '(empty)'}" for s, k in kw_rows)
    srcs = "\n".join(f"- {u}: {c}" for u, c in src_rows) or "- (none)"
    return FALLBACK.format(title=title, keywords=kws, sources=srcs), None


def run(args):
    if not args.title:
        return {"status": "fail", "error": "--title is required"}
    brief, tpath = build(args.title, args.keyword or [], args.source or [])
    warnings = []
    if not args.keyword:
        warnings.append("no keywords given; key1-key5 left as placeholders")
    if not args.source:
        warnings.append("no sources given; claims cannot be traced")
    result = {
        "status": "warn" if warnings else "ok",
        "template": tpath,
        "keywords": len(args.keyword or []),
        "sources": len(args.source or []),
        "warnings": warnings,
        "written": None,
    }
    if args.write:
        Path(args.write).write_text(brief, encoding="utf-8")
        result["written"] = args.write
    else:
        result["brief"] = brief
    return result


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "brief.md"
        ns = argparse.Namespace(
            title="Selftest topic", keyword=["alpha", "beta"],
            source=["https://example.com|a claim"], write=str(out),
        )
        res = run(ns)
        text = out.read_text(encoding="utf-8")
        assert res["written"] == str(out), res
        assert "Selftest topic" in text and "alpha" in text and "example.com" in text
    return {"status": "ok", "selftest": "brief_builder"}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--title")
    p.add_argument("--keyword", action="append", help="repeat up to 5 times (key1..key5)")
    p.add_argument("--source", action="append", help='"url|claim it supports"')
    p.add_argument("--write", metavar="PATH", help="write the brief to PATH (otherwise print)")
    p.add_argument("--json", action="store_true", help="emit JSON")
    p.add_argument("--selftest", action="store_true", help="offline self-check")
    args = p.parse_args(argv)
    result = selftest() if args.selftest else run(args)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
