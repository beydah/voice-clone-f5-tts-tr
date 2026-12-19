#!/usr/bin/env python3
"""Print a read-only evidence-collection command pack for an incident window. Runs nothing.

Profiles: base (identity, load, disk, memory, processes, ports, journal, kernel, cron, firewall),
docker (containers, events, logs, restarts), web (nginx/apache/caddy/traefik status and logs),
ssh (logins in the window, key fingerprints only). Every command is checked against a forbidden
pattern (rm, kill, restart, stop, prune, chmod, redirection to files...) and the pack fails if
one slips in. Run the commands only after the user approves; redact output with log_redact.py.

Usage:
  python evidence_commands.py --since 2026-01-02T00:45:00Z --until 2026-01-02T01:15:00Z --profile base,docker --json
  python evidence_commands.py --selftest --json
"""
import argparse
import json
import re
import sys

ISO_UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
FORBIDDEN = re.compile(
    r"\b(rm|rmi|kill|pkill|killall|restart|reload|stop|down|reboot|shutdown|prune|chmod|chown|mkfs|dd|truncate|tee)\b"
    r"|ufw (enable|disable|reset|allow|deny|delete)|iptables -[ADIF]|drop (table|database)|(?<![0-9&])>(?!&|/dev/null)|>>",
    re.IGNORECASE)


def is_unsafe(cmd: str) -> bool:
    return bool(FORBIDDEN.search(cmd))


def build(since: str, until: str, profiles: list[str]) -> list[dict]:
    js, ju = since.replace("T", " ").rstrip("Z") + " UTC", until.replace("T", " ").rstrip("Z") + " UTC"
    packs = {
        "base": [
            ("identity", "whoami; hostname; date -u; uptime", "session, clock and load"),
            ("disk", "df -hT; df -i", "disk and inode usage"),
            ("memory", "free -m; vmstat 1 5", "memory pressure and swap"),
            ("process", "ps -eo user,pid,ppid,lstart,etime,%cpu,%mem,cmd --sort=-%cpu | head -n 25", "top processes"),
            ("network", "ss -lntup; ss -s", "listening ports and connection summary"),
            ("journal", f"journalctl --since '{js}' --until '{ju}' --no-pager -o short-iso -p warning | tail -n 400", "warnings and errors in the window"),
            ("kernel", f"journalctl -k --since '{js}' --until '{ju}' --no-pager -o short-iso | tail -n 200", "OOM kills, segfaults, disk errors"),
            ("boots", "journalctl --list-boots --no-pager | tail -n 5", "does the journal cover the window"),
            ("persistence", "crontab -l; ls -la /etc/cron.d; systemctl list-timers --all --no-pager", "cron and timers"),
            ("failed", "systemctl --failed --no-pager", "failed units"),
            ("firewall", "ufw status verbose 2>/dev/null; nft list ruleset 2>/dev/null | head -n 80", "firewall state"),
        ],
        "docker": [
            ("docker", "docker ps -a --format 'table {{.Names}}\\t{{.Image}}\\t{{.Status}}\\t{{.Ports}}'", "containers and ports"),
            ("docker", f"docker events --since {since} --until {until}", "container events in the window"),
            ("docker", "docker inspect --format '{{.Name}} started={{.State.StartedAt}} restarts={{.RestartCount}} oom={{.State.OOMKilled}}' $(docker ps -aq)", "restarts and OOM flags"),
            ("docker", "docker system df", "image/volume disk usage (read-only)"),
            ("docker", f"for c in $(docker ps -aq); do echo \"== $c\"; docker logs --timestamps --since {since} --until {until} \"$c\" 2>&1 | tail -n 150; done", "container logs in the window"),
        ],
        "web": [
            ("web", "systemctl status nginx apache2 caddy --no-pager 2>/dev/null | head -n 60", "web server state"),
            ("web", "tail -n 300 /var/log/nginx/error.log 2>/dev/null; tail -n 300 /var/log/apache2/error.log 2>/dev/null", "web server error logs"),
            ("web", "awk '{print $9}' /var/log/nginx/access.log 2>/dev/null | sort | uniq -c | sort -rn | head", "status code distribution"),
        ],
        "ssh": [
            ("ssh", f"journalctl -u ssh -u sshd --since '{js}' --until '{ju}' --no-pager | tail -n 300", "SSH activity in the window"),
            ("ssh", "last -n 30 -F", "recent logins"),
            ("ssh", "ssh-keygen -lf ~/.ssh/authorized_keys", "key fingerprints only; never share key contents"),
        ],
    }
    out = []
    for p in profiles:
        out += [{"group": g, "command": c, "purpose": why} for g, c, why in packs.get(p, [])]
    return out


def run(since: str, until: str, profiles: list[str]) -> dict:
    if not (ISO_UTC.match(since) and ISO_UTC.match(until)) or since >= until:
        return {"status": "error", "error": "since/until must be ISO UTC (YYYY-MM-DDTHH:MM:SSZ) and since < until"}
    unknown = [p for p in profiles if p not in ("base", "docker", "web", "ssh")]
    if unknown:
        return {"status": "error", "error": f"unknown profile(s): {unknown}"}
    cmds = build(since, until, profiles)
    bad = [c["command"] for c in cmds if is_unsafe(c["command"])]
    if bad:
        return {"status": "fail", "error": "unsafe command generated", "commands": bad}
    return {"status": "ok", "since": since, "until": until, "count": len(cmds), "commands": cmds,
            "note": "Read-only. Run only after user approval; redact output with log_redact.py before sharing."}


def selftest() -> dict:
    res = run("2026-01-02T00:45:00Z", "2026-01-02T01:15:00Z", ["base", "docker", "web", "ssh"])
    traps = ["rm -rf /tmp/x", "docker restart app", "echo x > /etc/hosts", "systemctl stop nginx"]
    ok = res["status"] == "ok" and all(is_unsafe(t) for t in traps) and not is_unsafe("df -h 2>/dev/null")
    return {"status": "ok" if ok else "fail", "commands": res.get("count")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--since")
    ap.add_argument("--until")
    ap.add_argument("--profile", default="base", help="comma list: base,docker,web,ssh")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        res = selftest()
    elif not (a.since and a.until):
        res = {"status": "error", "error": "--since and --until are required"}
    else:
        res = run(a.since, a.until, [p.strip() for p in a.profile.split(",") if p.strip()])
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        for c in res.get("commands", []):
            print(f"# {c['purpose']}\n{c['command']}\n")
        print(res["status"])
    return 1 if res["status"] in ("error", "fail") else 0


if __name__ == "__main__":
    sys.exit(main())
