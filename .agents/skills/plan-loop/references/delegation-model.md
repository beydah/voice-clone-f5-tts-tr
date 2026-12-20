# Delegation Model — Model Ladder and Sub-Agent Rules

Detailed contract for `plan-loop` Stage 7. Other skills in the family refer
here when they delegate.

## Positioning

The model running the skill is the **manager/router**, not the implementer.
The job reduces to three steps:

1. Split the work into independent, self-contained parts.
2. Give each part to **the cheapest model that is adequate for it**.
3. Verify every returned result **with a command you run yourself**.

A sub-agent's "done" is **not** verification evidence. Verification includes at
least: reading the changed files to confirm they were really written, running
the relevant lint/build/test command, and confirming the plan's done criterion
with concrete evidence.

## Model ladder

Never inherit the environment default; choose deliberately per sub-agent.

| Task type | Claude Code (`Agent` tool `model`) | Codex | Antigravity/Gemini | Effort | Example |
| --- | --- | --- | --- | --- | --- |
| Mechanical: moves, renames, counts, format fixes | `haiku` | `sol` | `flash_lite` | low | `git mv` 67 files into a new folder |
| Search / discovery / inventory | `haiku` or `sonnet` | `sol` / `terra` | `flash` | low-medium | "Where does pattern X occur in these 9 repos?" |
| **Visual interpretation and review** | `haiku` or `sonnet` | `sol` / `terra` | `flash` | low-medium | Read a screenshot, report the page layout |
| Multi-step, judgement needed | `sonnet` | `terra` | `pro` | medium-high | Align role docs with the real state |
| Architecture / design / curriculum decision | `opus` | `luna` | `pro` | high | Design a seven-day training curriculum |

**Visual work is delegated on purpose.** Reading screenshots, interpreting page
layout and comparing designs are token-heavy but low on reasoning. Give them to
`haiku`/`sonnet` and ask for a **text report**; keep the image out of the
manager's context.

## When NOT to delegate

Delegation has its own cost: every sub-agent carries its own context window. On
small jobs that cost exceeds the benefit (measured: on easy tasks delegation
adds about a 60% markup with no performance gain).

**Do it directly** when:

- the work fits one file and one pass;
- the brief would be longer than the job itself;
- the result already sits in the manager's context (re-reading is waste).

**Delegate** when:

- the work spans many files/repos and intermediate output would needlessly fill the manager's context;
- independent parts can run in parallel;
- raw input is large but the result is small (search, inventory, visual review).

## Count and scope separation

- At most **5** sub-agents.
- No tight ordering dependency between them; if there is one, delegate one at a time, in order.
- **Scopes are split by file/directory and written explicitly in each prompt.**
  If two agents write the same file, one loses the other's edit. Put a "DO NOT
  touch these paths; another agent is running in parallel" block in every prompt.
- Give each sub-agent the relevant "Proposed Changes" section and the matching
  "Verification Plan" item from the plan file **verbatim**; do not let it
  reinterpret scope.

## Mandatory blocks in a sub-agent prompt

1. **Scope boundary** — paths to touch and paths not to touch.
2. **Work items** — numbered, each verifiable.
3. **Commit rule** — `git add -A` forbidden, stage by name; after any commit
   confirm with `git log -1 --oneline`; no push.
4. **No fabrication** — anything without evidence is not written; report it as
   "left open".
5. **Report format** — what was done, what could not be done, which command verified it.
6. **Render evidence (UI work)** — a UI task is not done until the agent has
   loaded the page with **seed data** (headless browser, `file://`), read the
   screenshot and listed what it saw. "node --check passed / did not open it in
   a browser" is not a completion claim (recurring lesson: 2026-09-28, 2026-10-04).
7. **Contract-conflict rule** — if a contract test or audit blocks the
   requested feature, stop and report. Never work around the rule (string
   concatenation, renaming, deleting the check); the coordinator decides
   whether the rule or the request changes.

### Lines to include verbatim in every prompt

Sub-agents do not read `RULES.toon`, so these lines go into the prompt itself
(lessons from parallel runs):

- `Do this work YOURSELF. Do not start sub-agents.`
- `Do NOT commit. Do NOT use git stash / checkout / reset / clean: another agent is working in the same working tree in parallel.`
- `Do NOT touch these paths: <the other agent's scope>.` (scope split by file/directory)
- For work that could touch a live system: `Do not send requests to the live system.` Live reads/writes stay with the
  coordinator; the repo's live-server safety rules (`LOCAL.md`/`RULES.toon`:
  stop on 403/429/timeout, no WAF probing, etc.) are never delegated to a
  sub-agent.

The coordinator verifies the returned report **with its own commands** (grep,
tests, `git status`). Even a sub-agent saying it ran `git stash` in a shared
tree is a warning: check the parallel agents' changes in place.

## Task-count rule

If the user gave fewer than 5 tasks, the manager finds the shortfall itself and
**completes it to 5** from repo state, open `TASKS.toon` items and failing tests.
It never invents tasks; each extra task shows its evidence.

## Closing

When all tasks are finished:

1. Commit in every affected repo (without asking; commits are local and
   reversible). If a remote exists, ask **only before push**, one line.
2. Post a short closing summary in chat:
   - **Completed** — what was done, which command verified it
   - **Blocked** — what, why, who can unblock
   - **Next 5 suggestions** — each with evidence

## Stage 8 — closing details

- Exactly 5 new task suggestions after the user's tasks are done, each from repo state, open
  `TASKS.toon` items, failing tests or this run's findings, with evidence. Do not suggest work
  the user rejected; do not implement or record them until the user picks.
- Commit in every affected repo without asking. Stage files by name (never `git add -A`: another
  session's staged files would leak in). Confirm with `git log -1 --oneline`; git maintenance
  noise such as `fatal: renaming pack` does not mean the commit failed. Ask one line before push.
- Closing summary in chat: `## Completed` (what / verifying command), `## Blocked` (what / why /
  who can unblock), `## Next 5 suggestions` (what / evidence / why).

## Stop conditions

- Task unclear or too broad: ask the user to narrow it.
- No role can be chosen and `.agents/roles/` is empty: ask; do not invent a role folder.
- Research surfaces a secret, credential or personal data: do not record it; report the risk.
- Conflict with an existing skill/tool/test: propose an update; do not overwrite.
- More than 15 new files (5+5+5): get approval.
- Stage 1 needs more than 8 fixes: do 5-8, list the rest in "Open Notes".
- The project defines its own `/plan-loop`-like flow: use it instead.
- A sub-agent's output cannot be verified: do not call it done; tell the user.
