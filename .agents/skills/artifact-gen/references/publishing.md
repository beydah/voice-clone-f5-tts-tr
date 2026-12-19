# Publishing

Read this when the verified artifact is to be published, republished, or kept locally only.
Publishing to an external system is a separate step that needs the user's approval.

## 1. Local copy first

- The full HTML always stays in the outputs folder (or the path `LOCAL.md` names), in the same step as any publish.
- Name: `<topic>_<n>.html` or `<topic>.artifact.html`; keep the name stable across rebuilds so history is a git diff, not a pile of files.
- Commit the source and the script with the output; commit message states what changed and why.

## 2. Versioning

| Situation | Action |
|---|---|
| First publish | Create the artifact; record its id/slug and URL in `LOCAL.md` or a `state/` file |
| Content or data changed | Republish to the **same** artifact as a new version; never create a second artifact for the same page |
| Layout or script changed only | New version with a short label saying so |
| Rollback needed | Republish the previous local file (from git) as a new version; do not delete versions |

Before republishing, read the live version's current id and pass it as the base so a concurrent edit is not overwritten; if it moved, re-read, re-diff and retry.

## 3. Republish procedure

1. Confirm verification passed (see [verification-checklist.md](verification-checklist.md)).
2. Read the live artifact state (id, version, sharing level). Keep the sharing level as it is; never widen it without the user's say-so.
3. Publish the file from disk where the tool allows it; otherwise send the full document.
4. Re-open the published URL and confirm the new version loads and the key numbers match.
5. Record the version id and date in the state file.

## 4. What not to publish

- Pages containing secrets, personal data or internal-only details, even if the sharing level is private; strip them first.
- Pages that impersonate a real organization or person, or show fabricated records as genuine.
- Unverified output: a build that skipped checks is delivered as a local draft only.

## 5. Report

Files written, facts checked, publish link and version (or "local only"), sharing level, risks.
