#!/usr/bin/env python3
"""TCP-connect check of a server you operate: which ports look open from this network.

Compares open ports with --expected (default 22,80,443). Unused control ports are probed first:
if they also look open, this network (antivirus, filter, proxy) is answering connections itself
and the result is untrustworthy (needs_review). Connects and closes only; sends no data.
Only run it against hosts the user owns or is authorised to test.

Usage:
  python port_exposure_check.py --host server.example.com --ports 22,80,443,3306,5432,6379,8080 --json
  python port_exposure_check.py --selftest --json
"""
import argparse
import json
import socket
import sys

DEFAULT_PORTS = [22, 80, 443, 3000, 3306, 5432, 6379, 8000, 8080, 9000]
DEFAULT_EXPECTED = [22, 80, 443]
CONTROL_PORTS = [47, 31337, 49999]


def parse_ports(text, default):
    vals = [p.strip() for p in (text or "").split(",") if p.strip()]
    return [int(p) for p in vals if p.isdigit() and 0 < int(p) < 65536] or list(default)


def probe(host, port, timeout):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return "open"
    except socket.timeout:
        return "timeout"
    except ConnectionRefusedError:
        return "closed"
    except OSError:
        return "unreachable"


def check(host, ports, expected, timeout=3.0, prober=probe, control=CONTROL_PORTS):
    if not host:
        return {"status": "error", "error": "--host is required"}
    ctrl = {p: prober(host, p, timeout) for p in control}
    if any(s == "open" for s in ctrl.values()):
        return {"status": "needs_review", "network_misleading": True, "control_ports": {str(p): s for p, s in ctrl.items()},
                "error": "unused control ports also look open; check `ss -ltn` on the server or test from another network"}
    res = {p: prober(host, p, timeout) for p in ports}
    open_ = sorted(p for p, s in res.items() if s == "open")
    unexpected = [p for p in open_ if p not in expected]
    missing = [p for p in expected if p in res and res[p] != "open"]
    return {"status": "pass" if not unexpected and not missing else "needs_review", "results": {str(p): s for p, s in res.items()},
            "open": open_, "unexpected_open": unexpected, "expected_but_closed": missing}


def selftest() -> dict:
    fake = {22: "open", 80: "open", 443: "open", 6379: "open"}
    r = check("h", [22, 80, 443, 6379, 5432], [22, 80, 443], prober=lambda h, p, t: fake.get(p, "closed"))
    m = check("h", [22], [22], prober=lambda h, p, t: "open")
    ok = r["unexpected_open"] == [6379] and r["status"] == "needs_review" and m.get("network_misleading")
    return {"status": "ok" if ok else "fail"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--host")
    ap.add_argument("--ports")
    ap.add_argument("--expected")
    ap.add_argument("--timeout", type=float, default=3.0)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    res = selftest() if a.selftest else check(a.host, parse_ports(a.ports, DEFAULT_PORTS), parse_ports(a.expected, DEFAULT_EXPECTED), a.timeout)
    print(json.dumps(res, indent=2) if a.json else res["status"])
    return 1 if res["status"] in ("error", "fail") else 0


if __name__ == "__main__":
    sys.exit(main())
