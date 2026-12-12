# Skill Suggestion Guide

How to pick the five "unused but useful skills" in `goodbye` Step 2.

## Procedure

1. Detect the harness (directory markers, tool list). Suggestions must be
   specific to it.
2. Read that harness's own native inventory: in Claude Code the "available
   skills" list in the session-start reminder. Never copy the list into a file;
   inventories change per version and copies go stale.
3. Walk through the session by job type and note which job lacked a skill.
4. Pick up to five native skills that fit a job done by hand and were never
   invoked this session.
5. Project pattern files under `.agents/skills/**` are out of scope unless the
   native inventory has no candidates; label them "project pattern".

## Job-to-skill mapping (by capability, not by name)

| Job seen in session | Look for a skill that... |
| --- | --- |
| Hand-editing many files for cleanliness | reviews or simplifies changed code |
| Debugging a failing test | enforces systematic debugging |
| Writing a feature plan | structures plans and specs |
| Research of a library or API | looks up current documentation |
| Browser or UI verification | drives a browser and takes screenshots |
| Changing settings, permissions or hooks | edits harness configuration |
| Repeating the same prompt | runs a prompt on an interval or schedule |
| Producing a document, slide or sheet | generates that file type |
| Security-sensitive change | reviews for vulnerabilities |

## Item format

- **Skill**: name, with harness (for example "Claude Code: `/simplify`").
- **When it would have helped**: the concrete moment in this session.
- **How to trigger**: what the user would have typed.

## Quality bar

- Cite a real moment; "you could have used code-review" alone is rejected.
- Fewer than five true fits means report fewer.
- Do not suggest a skill the user has rejected before.
- If the same missed skill shows up a third time, propose a permanent rule that
  triggers it.
