---
name: ops-triage
description: >
  Server and incident triage from symptom to closed incident note: read-only evidence first
  (endpoint, TLS and port checks, a generated read-only command pack), log redaction before any
  quoting, 1-3 hypotheses with distinguishing checks, then safe next actions behind explicit
  approval gates, verification and a written incident record. Use when the user reports an
  infrastructure problem: "site is down", "502", "deploy failed", "disk full", "SSL error",
  "certificate expired", "workflow/cron not running", "server slow", "is this port open",
  "/ops-triage". Not for page-level site quality crawls (site-check-up) or SEO audits
  (search-audit). Hosts, providers, runbook paths and service names live in LOCAL.md.
---

# ops-triage

Read `LOCAL.md` first: host names, service list, log locations, runbook and inventory paths,
incident folder, which tools may run where. Nothing host-specific belongs in this file.

`S = .agents/skills/ops-triage/scripts`. All scripts are read-only unless `--write`.

## Workflow

1. Symptom. One sentence: what is broken, since when, what changed, who is affected.
2. Open the record. `python $S/incident_new.py "<title>" --system <system> --dir <incident dir> --write --json`
   (default dir `docs/incidents/`; template `templates/incident.toon`).
3. Collect evidence, read-only.
   - `python $S/endpoint_check.py --url <url> --json` (HTTP status, latency, TLS validity, days to expiry).
   - `python $S/port_exposure_check.py --host <own host> --ports <list> --json` (only hosts the user owns).
   - `python $S/evidence_commands.py --since <UTC> --until <UTC> --profile base,docker,web,ssh --json`
     prints commands for the server; the user (or an approved read-only session) runs them.
   - Before reading or quoting any log: `python $S/log_redact.py <log> --out <log>.redacted --write --json`.
     Quote only the redacted copy.
4. Runbook. Check `references/triage-checklist.md` and the project runbook named in LOCAL.md for a
   matching recipe; compare versions/ports with the project inventory if one exists.
5. Hypotheses. The 1-3 most likely causes, each with one check that tells them apart. Run the checks.
6. Propose the fix. Exact command, target, expected effect, backup/rollback. Anything that writes,
   restarts or deletes waits for an explicit "yes"; write-capable tools run dry first.
7. Verify. Re-run the check that showed the symptom; paste the result into the record.
8. Close. Fill root cause, fix and prevention; set status `resolved`; add a runbook entry if it can
   recur; append one line to the role's MEMORY (append-only).

## Boundaries

- Read-only until the user says yes: restarts, deploys, deletes, DNS and firewall changes are
  production writes and cannot always be undone.
- Never write secret values into notes, logs or chat, and never ask the user for tokens or
  passwords; name `.env` keys instead. Quote logs only after redaction.
- Port checks only against hosts the user owns.
- Never delete or overwrite backups; restore only on approval.

## Harness

Claude Code (`~/.claude/skills/`), Codex (`~/.codex/skills/`) and Antigravity / Gemini
(`~/.gemini/antigravity/skills/`) load this folder from the repo `.agents/skills/` or the global path.
Cursor and MiniMax Code read `~/.claude/skills`, `~/.codex/skills` and `~/.agents/skills`; OpenBot
imports the skill as a zip.

## File map

| Path | Purpose |
|---|---|
| `scripts/incident_new.py` | create `YYMMDD_<slug>.toon` from the template (no overwrite) |
| `scripts/log_redact.py` | mask keys, tokens, credentials, JWTs, e-mails, IPs |
| `scripts/evidence_commands.py` | read-only command pack for an incident window, unsafe-command guard |
| `scripts/endpoint_check.py` | HTTP + TLS reachability and certificate expiry |
| `scripts/port_exposure_check.py` | open-port check with a misleading-network guard |
| `references/triage-checklist.md` | first five minutes, symptom -> first check, approval gates |
| `templates/incident.toon` | incident record template |

Every script supports `--json` (with `status`) and an offline `--selftest --json`.

## Structured outputs

Incident, timeline, impact, recovery-plan and postmortem records are TOON: fill the matching
`templates/*.toon`; `references/example-*.toon` shows a filled example of each.
