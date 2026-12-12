"""Read-only static checks for an explicitly selected HTML artifact."""
from __future__ import annotations
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import sys

class Parser(argparse.ArgumentParser):
    def error(self, message):
        if "--json" in sys.argv:
            print(json.dumps({"status": "fail", "error": message, "network_performed": False}))
            raise SystemExit(2)
        super().error(message)

class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.has_lang = self.has_viewport = self.has_title = False
        self.h1_count = 0
        self.remote_assets = 0
    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "html": self.has_lang = bool(attrs.get("lang"))
        if tag == "meta" and attrs.get("name", "").lower() == "viewport": self.has_viewport = True
        if tag == "title": self.has_title = True
        if tag == "h1": self.h1_count += 1
        if tag in {"script", "link", "img", "iframe"} and any(str(attrs.get(k, "")).startswith(("https://", "http://", "//")) for k in ("src", "href")):
            self.remote_assets += 1

def audit(root: Path, relative: str | None) -> dict:
    base = root.resolve()
    result = {"status": "pass", "root": str(base), "network_performed": False, "issues": []}
    if not base.is_dir():
        return {**result, "status": "fail", "issues": ["Target root does not exist"]}
    if not relative:
        return {**result, "status": "warn", "issues": ["Select one HTML artifact with --input; no file content was read"]}
    path = (base / relative).resolve()
    if not path.is_relative_to(base) or path.suffix.lower() not in {".html", ".htm"} or not path.is_file():
        return {**result, "status": "fail", "issues": ["Input must be an existing HTML file inside the target root"]}
    if path.stat().st_size > 2 * 1024 * 1024:
        return {**result, "status": "fail", "issues": ["Input exceeds the 2 MiB static inspection limit"]}
    try:
        doc = Document()
        doc.feed(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError) as exc:
        return {**result, "status": "fail", "issues": [f"Cannot read input: {type(exc).__name__}"]}
    issues = []
    if not doc.has_lang: issues.append("Missing document language")
    if not doc.has_viewport: issues.append("Missing viewport metadata")
    if not doc.has_title: issues.append("Missing title element")
    if doc.h1_count != 1: issues.append("Expected one primary heading")
    if doc.remote_assets: issues.append("Remote assets require an explicit online delivery choice")
    return {**result, "status": "warn" if issues else "pass", "input": path.relative_to(base).as_posix(), "issues": issues, "h1_count": doc.h1_count, "remote_asset_count": doc.remote_assets}

def main():
    parser = Parser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--input")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = audit(args.root, args.input)
    print(json.dumps(result, ensure_ascii=True) if args.json else f"{result['status']}: " + "; ".join(result["issues"]))
    return {"pass": 0, "warn": 1, "fail": 2}[result["status"]]

if __name__ == "__main__":
    raise SystemExit(main())
