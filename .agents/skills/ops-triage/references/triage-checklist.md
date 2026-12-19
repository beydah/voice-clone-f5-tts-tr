# Triage checklist

## First five minutes (read-only)

1. Is it down for everyone? `endpoint_check.py` from here; ask the user for one outside view.
2. What changed? Last deploy, config edit, certificate renewal, DNS change, plan/billing change.
3. Resources: disk full, inodes, memory/OOM, CPU steal, file descriptors.
4. The service itself: process/container up? restart loop? last 200 log lines (redacted).
5. Dependencies: database, cache, queue, DNS, upstream API, TLS certificate.

## Common symptom -> first check

| Symptom | First checks |
|---|---|
| 502/504 from proxy | upstream container/process up, upstream port, proxy error log, timeouts |
| 500 | application error log, recent deploy, DB connectivity, disk full |
| TLS/SSL error | `endpoint_check.py` days_left and issuer, chain sent by server, clock skew |
| Slow | load, swap, DB slow log, external API latency, cache hit rate |
| Deploy failed | build log, image pull/auth, disk space, health check path |
| Disk full | `df -h`, `du -xh / --max-depth=2`, logs, docker images/volumes, backups |
| Job/workflow not running | scheduler/queue worker up, credentials expired, last successful run |
| Unexpected open port | `port_exposure_check.py`, `ss -lntup`, firewall vs. container port publishing |

## Approval gates

- Anything that writes, restarts, deletes, rotates or changes config needs: a backup or rollback
  path, the exact command, the expected effect, and an explicit "yes" from the user.
- Run write-capable tools in dry-run first; add `--apply`/`--run` only after approval.
- Never ask the user for tokens or passwords; refer to secrets by their key name.
