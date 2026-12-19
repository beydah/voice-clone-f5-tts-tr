#!/usr/bin/env python3
"""Read-only reachability check: HTTP status, latency, TLS validity and certificate expiry.

For every URL: one GET without credentials (status, ms, redirect target, HSTS header) and, for
https, a TLS handshake reporting verification result, issuer, days until expiry (warn < 30) and
hostname mismatch. URLs come from --url (repeatable) or --urls-file (one per line).
Status: pass | needs_review (cert < 30 days, 4xx) | fail (5xx, unreachable, TLS invalid/expired).

Usage:
  python endpoint_check.py --url https://example.com/health --json
  python endpoint_check.py --selftest --json
"""
import argparse
import json
import socket
import ssl
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

UA = "ops-triage-endpoint-check/1"
WARN_DAYS = 30
RANK = {"pass": 0, "needs_review": 1, "fail": 2}


def http_probe(url: str, timeout: float) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            code, final, hsts = r.status, r.geturl(), r.headers.get("Strict-Transport-Security")
        err = None
    except urllib.error.HTTPError as e:
        code, final, hsts, err = e.code, url, None, None
    except (urllib.error.URLError, OSError, ValueError) as e:
        code, final, hsts, err = None, url, None, str(getattr(e, "reason", e))[:200]
    return {"http_status": code, "ms": round((time.monotonic() - t0) * 1000), "final_url": final, "hsts": bool(hsts), "error": err}


def days_left(not_after: str, now: datetime | None = None) -> int:
    exp = datetime.fromtimestamp(ssl.cert_time_to_seconds(not_after), tz=timezone.utc)
    return (exp - (now or datetime.now(timezone.utc))).days


def tls_probe(host: str, port: int, timeout: float) -> dict:
    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((host, port), timeout=timeout) as s, ctx.wrap_socket(s, server_hostname=host) as t:
            cert = t.getpeercert()
        issuer = dict(x[0] for x in cert.get("issuer", ()))
        return {"verified": True, "issuer": issuer.get("organizationName") or issuer.get("commonName", ""),
                "not_after": cert.get("notAfter"), "days_left": days_left(cert["notAfter"]), "error": None}
    except ssl.SSLCertVerificationError as e:
        return {"verified": False, "error": f"verify failed: {e.verify_message}"}
    except (OSError, ssl.SSLError) as e:
        return {"verified": False, "error": str(e)[:200]}


def classify(http: dict, tls: dict | None) -> str:
    st = "pass"
    code = http.get("http_status")
    if code is None or code >= 500:
        st = "fail"
    elif code >= 400:
        st = "needs_review"
    if tls is not None:
        if not tls.get("verified") or (tls.get("days_left") is not None and tls["days_left"] < 0):
            st = "fail"
        elif tls.get("days_left") is not None and tls["days_left"] < WARN_DAYS and RANK[st] < 1:
            st = "needs_review"
    return st


def check(urls: list[str], timeout: float) -> dict:
    results = []
    for u in urls:
        sp = urlsplit(u)
        http = http_probe(u, timeout)
        tls = tls_probe(sp.hostname, sp.port or 443, timeout) if sp.scheme == "https" and sp.hostname else None
        results.append({"url": u, **http, "tls": tls, "status": classify(http, tls)})
    overall = max((r["status"] for r in results), key=RANK.get, default="needs_review")
    return {"status": overall if results else "needs_review", "checked": len(results), "results": results}


def selftest() -> dict:
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    ok = (days_left("Jan 31 00:00:00 2026 GMT", now) == 30
          and classify({"http_status": 200}, {"verified": True, "days_left": 10}) == "needs_review"
          and classify({"http_status": 502}, None) == "fail"
          and classify({"http_status": 200}, {"verified": False}) == "fail"
          and classify({"http_status": 301}, {"verified": True, "days_left": 90}) == "pass")
    return {"status": "ok" if ok else "fail"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", action="append", default=[])
    ap.add_argument("--urls-file", type=Path)
    ap.add_argument("--timeout", type=float, default=10)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        res = selftest()
    else:
        urls = list(a.url)
        if a.urls_file:
            urls += [x.strip() for x in a.urls_file.read_text(encoding="utf-8").splitlines() if x.strip().startswith("http")]
        res = check(urls, a.timeout) if urls else {"status": "error", "error": "give --url or --urls-file"}
    print(json.dumps(res, indent=2) if a.json else res["status"])
    return 1 if res["status"] in ("error", "fail") else 0


if __name__ == "__main__":
    sys.exit(main())
