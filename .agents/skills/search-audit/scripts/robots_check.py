#!/usr/bin/env python3
"""Check robots.txt, including rules for common AI crawlers.

Parses user-agent groups, reports sitemaps, whether the whole site is blocked
for generic crawlers, and for each AI bot whether it is explicitly allowed,
explicitly blocked, or unspecified (falls back to the * group). The network is
used only when the source is an http(s) URL (a bare site URL gets /robots.txt
appended). Read-only.

Usage:
  python robots_check.py --source https://example.com --json
  python robots_check.py --source robots.txt --json
  python robots_check.py --selftest --json
"""
import argparse
import json
import sys
import tempfile
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

UA = "search-audit-script/1.0"
AI_BOTS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot",
           "Claude-User", "PerplexityBot", "Perplexity-User", "Google-Extended",
           "Applebot-Extended", "CCBot", "Bytespider", "Amazonbot", "meta-externalagent"]


def load(source, timeout=15):
    if source.lower().startswith(("http://", "https://")):
        if not urlparse(source).path.endswith("robots.txt"):
            source = source.rstrip("/") + "/robots.txt"
        req = urllib.request.Request(source, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8", "replace")
    return Path(source).read_text(encoding="utf-8", errors="replace")


def parse(text):
    groups, sitemaps, cur, last_was_ua = [], [], None, False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, _, val = line.partition(":")
        key, val = key.strip().lower(), val.strip()
        if key == "user-agent":
            if cur is None or not last_was_ua:
                cur = {"agents": [], "rules": []}
                groups.append(cur)
            cur["agents"].append(val.lower())
            last_was_ua = True
            continue
        last_was_ua = False
        if key == "sitemap":
            sitemaps.append(val)
        elif key in ("allow", "disallow") and cur is not None:
            cur["rules"].append((key, val))
    return groups, sitemaps


def blocks_root(rules):
    """True when the group disallows '/' and nothing re-allows '/'."""
    dis = any(k == "disallow" and v == "/" for k, v in rules)
    allow = any(k == "allow" and v in ("/", "") for k, v in rules)
    return dis and not allow


def bot_status(groups, bot):
    b = bot.lower()
    for g in groups:
        if b in g["agents"]:
            return "blocked" if blocks_root(g["rules"]) else "allowed"
    return "unspecified"


def analyze(text):
    groups, sitemaps = parse(text)
    star = [g for g in groups if "*" in g["agents"]]
    star_blocked = any(blocks_root(g["rules"]) for g in star)
    bots = {b: bot_status(groups, b) for b in AI_BOTS}
    issues = []
    if not groups:
        issues.append("no_user_agent_groups")
    if star_blocked:
        issues.append("all_crawlers_blocked")
    if not sitemaps:
        issues.append("no_sitemap_directive")
    unspecified = [b for b, s in bots.items() if s == "unspecified"]
    if len(unspecified) == len(bots):
        issues.append("no_explicit_ai_bot_rules")
    status = "fail" if star_blocked or not groups else ("warn" if issues else "ok")
    return {"status": status, "groups": len(groups), "sitemaps": sitemaps,
            "ai_bots": bots, "issues": issues,
            "ai_blocked": [b for b, s in bots.items() if s == "blocked"]}


SAMPLE = """User-agent: *
Disallow: /admin/

User-agent: GPTBot
User-agent: ClaudeBot
Allow: /

User-agent: CCBot
Disallow: /

Sitemap: https://example.com/sitemap.xml
"""


def selftest():
    res = analyze(SAMPLE)
    assert res["status"] == "ok" or res["status"] == "warn", res
    assert res["ai_bots"]["GPTBot"] == "allowed" and res["ai_bots"]["ClaudeBot"] == "allowed"
    assert res["ai_bots"]["CCBot"] == "blocked" and res["ai_bots"]["PerplexityBot"] == "unspecified"
    assert analyze("User-agent: *\nDisallow: /\n")["status"] == "fail"
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "robots.txt"
        f.write_text(SAMPLE, encoding="utf-8")
        assert analyze(load(str(f)))["sitemaps"] == ["https://example.com/sitemap.xml"]
    return {"status": "ok", "selftest": "robots_check"}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--source", help="site URL, robots.txt URL or local file")
    p.add_argument("--timeout", type=int, default=15)
    p.add_argument("--json", action="store_true")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args(argv)
    if a.selftest:
        result = selftest()
    elif not a.source:
        result = {"status": "fail", "error": "--source is required"}
    else:
        try:
            result = analyze(load(a.source, a.timeout))
            result["source"] = a.source
        except Exception as e:
            result = {"status": "fail", "error": f"{type(e).__name__}: {e}"}
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
