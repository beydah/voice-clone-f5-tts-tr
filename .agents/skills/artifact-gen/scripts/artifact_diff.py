#!/usr/bin/env python3
"""Compare two builds of an HTML artifact.

Reports byte and visible-word deltas, element ids added or removed, numbers
that appeared or disappeared in the visible text, and a short unified diff of
the text. Status warn when ids were removed or the size changed by more than
--max-size-change percent. Read-only.

Usage:
  python artifact_diff.py --old previous.html --new current.html [--max-size-change 25] --json
  python artifact_diff.py --selftest --json
"""
import argparse
import difflib
import json
import re
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path


class Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.ids, self._skip = [], [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
        for k, v in attrs:
            if k == "id" and v:
                self.ids.append(v)

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1
        if tag in ("p", "div", "li", "tr", "h1", "h2", "h3", "section"):
            self.parts.append("\n")

    def handle_data(self, data):
        if not self._skip and data.strip():
            self.parts.append(data.strip() + " ")


def extract(html):
    p = Text()
    p.feed(html)
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in "".join(p.parts).splitlines()]
    return [ln for ln in lines if ln], set(p.ids)


def numbers(lines):
    return set(re.findall(r"\d[\d,.]*\d|\d", " ".join(lines)))


def compare(old, new, max_change):
    ol, oi = extract(old)
    nl, ni = extract(new)
    ob, nb = len(old.encode("utf-8")), len(new.encode("utf-8"))
    change = 100.0 * (nb - ob) / ob if ob else 0.0
    on, nn = numbers(ol), numbers(nl)
    flags = []
    if oi - ni:
        flags.append("ids_removed")
    if abs(change) > max_change:
        flags.append("size_change_over_limit")
    diff = list(difflib.unified_diff(ol, nl, "old", "new", n=0, lineterm=""))
    return {
        "status": "warn" if flags else "ok",
        "bytes_old": ob, "bytes_new": nb, "size_change_pct": round(change, 1),
        "words_old": sum(len(x.split()) for x in ol), "words_new": sum(len(x.split()) for x in nl),
        "ids_added": sorted(ni - oi), "ids_removed": sorted(oi - ni),
        "numbers_added": sorted(nn - on)[:30], "numbers_removed": sorted(on - nn)[:30],
        "flags": flags, "diff_preview": diff[:40],
    }


def selftest():
    old = "<html><body><h1 id='t'>Report</h1><p id='a'>Users: 120</p><script>var q=999;</script></body></html>"
    new = "<html><body><h1 id='t'>Report</h1><p id='a'>Users: 135</p><p id='b'>New row</p></body></html>"
    res = compare(old, new, 100)
    assert res["numbers_added"] == ["135"] and res["numbers_removed"] == ["120"], res
    assert res["ids_added"] == ["b"] and res["status"] == "ok"
    assert "ids_removed" in compare(new, old, 100)["flags"]
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp) / "a.html", Path(tmp) / "b.html"
        a.write_text(old, encoding="utf-8")
        b.write_text(new, encoding="utf-8")
        assert compare(a.read_text(encoding="utf-8"), b.read_text(encoding="utf-8"), 100)["words_new"] > 0
    return {"status": "ok", "selftest": "artifact_diff"}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--old")
    p.add_argument("--new")
    p.add_argument("--max-size-change", type=float, default=25.0, help="percent")
    p.add_argument("--json", action="store_true")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args(argv)
    if a.selftest:
        result = selftest()
    elif not (a.old and a.new and Path(a.old).is_file() and Path(a.new).is_file()):
        result = {"status": "fail", "error": "--old and --new must be existing files"}
    else:
        result = compare(Path(a.old).read_text(encoding="utf-8", errors="replace"),
                         Path(a.new).read_text(encoding="utf-8", errors="replace"), a.max_size_change)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
