"""Opt-in, unauthenticated single-page metadata probe; offline by default."""
from __future__ import annotations
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit, parse_qs
from urllib.request import Request, urlopen

class Parser(argparse.ArgumentParser):
    def error(self, message):
        if "--json" in sys.argv:
            print(json.dumps({"status": "fail", "error": message, "network_performed": False}))
            raise SystemExit(2)
        super().error(message)

def safe_url(value):
    parsed = urlsplit(value)
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, "", ""))

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ""
        self.in_title = False
        self.lang = self.description = self.canonical = None
        self.viewport = False
        self.h1_count = 0
    def handle_starttag(self, tag, attributes):
        a = dict(attributes)
        if tag == "html": self.lang = a.get("lang")
        if tag == "title": self.in_title = True
        if tag == "h1": self.h1_count += 1
        if tag == "meta":
            if a.get("name", "").lower() == "description": self.description = bool(a.get("content"))
            if a.get("name", "").lower() == "viewport": self.viewport = True
        if tag == "link" and "canonical" in a.get("rel", "").lower().split(): self.canonical = safe_url(a.get("href", ""))[:250]
    def handle_endtag(self, tag):
        if tag == "title": self.in_title = False
    def handle_data(self, value):
        if self.in_title: self.title = (self.title + value)[:120]

def probe(root: Path, url: str | None) -> dict:
    result = {"status": "warn", "root": str(root.resolve()), "network_performed": False, "issues": []}
    if not root.is_dir(): return {**result, "status": "fail", "issues": ["Target root does not exist"]}
    if not url: return {**result, "issues": ["No --url supplied; offline mode performed no network request"]}
    try:
        parsed = urlsplit(url)
        if parsed.scheme not in {"https", "http"} or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Use an explicit HTTP(S) URL without embedded credentials")
        forbidden = {"token", "access_token", "api_key", "key", "password", "secret", "authorization"}
        if forbidden.intersection(k.lower() for k in parse_qs(parsed.query)):
            raise ValueError("Credential-like URL query parameters are not accepted")
    except ValueError as exc:
        return {**result, "status": "fail", "issues": [str(exc)]}
    result.update(network_performed=True, url=safe_url(url))
    try:
        request = Request(url, headers={"User-Agent": "WorkspacePageAudit/1.0", "Accept": "text/html"})
        with urlopen(request, timeout=10) as response:
            if "text/html" not in response.headers.get("Content-Type", "").lower():
                return {**result, "status": "warn", "issues": ["Selected URL did not return HTML"], "http_status": response.status}
            data = response.read(524289)
            page = Page()
            page.feed(data[:524288].decode(response.headers.get_content_charset() or "utf-8", errors="replace"))
            issues = []
            if len(data) > 524288: issues.append("HTML truncated at 512 KiB; inspection is partial")
            if not page.title.strip(): issues.append("Missing title")
            if not page.description: issues.append("Missing description")
            if not page.lang: issues.append("Missing language")
            if not page.viewport: issues.append("Missing viewport")
            if page.h1_count != 1: issues.append("Expected one primary heading")
            return {**result, "status": "warn" if issues else "pass", "http_status": response.status, "final_url": safe_url(response.url), "title": page.title.strip(), "canonical": page.canonical, "h1_count": page.h1_count, "issues": issues}
    except (HTTPError, URLError, TimeoutError, OSError) as exc:
        return {**result, "status": "fail", "issues": [f"Request failed: {type(exc).__name__}"]}

def main():
    parser = Parser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--url")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = probe(args.root, args.url)
    print(json.dumps(result, ensure_ascii=True) if args.json else f"{result['status']}: " + "; ".join(result["issues"]))
    return {"pass": 0, "warn": 1, "fail": 2}[result["status"]]

if __name__ == "__main__":
    raise SystemExit(main())
