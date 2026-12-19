#!/usr/bin/env python3
"""Mask secrets and personal data in a log before anyone reads or quotes it.

Masks: private-key blocks, Bearer/Basic tokens, key=/token=/password=/secret= values, credentials
in URLs (scheme://user:pass@), API-key headers, JWTs, long mixed tokens, e-mail addresses and
(unless --keep-ip) IPv4/IPv6 addresses. Prints only counts unless --out is given with --write.

Usage:
  python log_redact.py app.log --out app.redacted.log --write --json
  python log_redact.py --selftest --json
"""
import argparse
import json
import re
import sys
from pathlib import Path

RULES = [
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S), "[REDACTED_PRIVATE_KEY]"),
    ("auth_header", re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{8,}"), r"\1 [REDACTED]"),
    ("url_credentials", re.compile(r"(?i)\b([a-z][a-z0-9+.-]*://)[^\s:/@]+:[^\s@/]+@"), r"\1[REDACTED]@"),
    ("api_key_header", re.compile(r"(?i)\b(x-[a-z0-9-]*(?:key|token)\s*[:=]\s*)\S+"), r"\1[REDACTED]"),
    ("key_value", re.compile(r"(?i)\b([A-Z0-9_.-]*(?:password|passwd|pwd|secret|token|api[_-]?key|apikey|access[_-]?key|private[_-]?key|client[_-]?secret)[A-Z0-9_]*)(\s*[=:]\s*|\"\s*:\s*\")([^\s\"',;&]+)"), r"\1\2[REDACTED]"),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"), "[REDACTED_JWT]"),
    ("long_token", re.compile(r"\b(?=[A-Za-z0-9_-]*\d)(?=[A-Za-z0-9_-]*[A-Za-z])[A-Za-z0-9_-]{32,}\b"), "[REDACTED_TOKEN]"),
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
]
IP_RULES = [
    ("ipv4", re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b"), "[REDACTED_IP]"),
    ("ipv6", re.compile(r"\b(?:[0-9a-fA-F]{1,4}:){4,7}[0-9a-fA-F]{1,4}\b"), "[REDACTED_IP]"),
]


def redact(text: str, keep_ip: bool = False):
    counts = {}
    for name, rx, repl in RULES + ([] if keep_ip else IP_RULES):
        text, n = rx.subn(repl, text)
        if n:
            counts[name] = counts.get(name, 0) + n
    return text, counts


def selftest() -> dict:
    raw = ("Authorization: Bearer abcdefghijklmnop\nDB_PASSWORD=hunter2\npostgres://app:s3cret@db:5432/x\n"
           "from 203.0.113.7 user ops@example.com token eyJhbGciOiJIUzI1.eyJzdWIiOiIxMjM0.SflKxwRJSMeKKF2QT4fw\n")
    clean, counts = redact(raw)
    leaked = [s for s in ("abcdefghijklmnop", "hunter2", "s3cret", "203.0.113.7", "ops@example.com", "SflKxwRJ") if s in clean]
    return {"status": "fail" if leaked else "ok", "leaked": leaked, "redactions": counts}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("log", nargs="?", type=Path)
    ap.add_argument("--out", type=Path, help="redacted copy path (needs --write)")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--keep-ip", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        res = selftest()
    elif not a.log or not a.log.is_file():
        res = {"status": "error", "error": "log file not found"}
    else:
        clean, counts = redact(a.log.read_text(encoding="utf-8", errors="replace"), a.keep_ip)
        written = bool(a.out and a.write)
        if written:
            a.out.parent.mkdir(parents=True, exist_ok=True)
            a.out.write_text(clean, encoding="utf-8")
        res = {"status": "ok", "input": str(a.log), "output": str(a.out) if written else None,
               "lines": clean.count("\n") + 1, "redactions": counts, "total_redactions": sum(counts.values())}
    print(json.dumps(res, indent=2) if a.json else res["status"])
    return 1 if res["status"] in ("error", "fail") else 0


if __name__ == "__main__":
    sys.exit(main())
