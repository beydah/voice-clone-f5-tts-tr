# Context - <YYYY-MM-DD> (welcome)

HEAD: <full git sha>
Date: <YYYY-MM-DD>
Mode: <first-time | returning>
Role: <role or none>

## Project summary (10 lines max)
1. <what the repo is>
2. <main folders and what they hold>
3. <build / test commands>
4. <active roles>
5. <current focus>

## Latest work
- <commit or file> - <one line>

## Open / awaiting decision
- <item> - <who decides>

Cache rule: same HEAD -> reuse this file, no rescan; different HEAD -> read only
changed files (`git diff --name-status <sha>..HEAD`), then update.
