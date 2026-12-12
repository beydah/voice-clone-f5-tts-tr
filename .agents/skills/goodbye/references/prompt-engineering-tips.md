# Prompt and Context Engineering Tips

Catalogue for `goodbye` Step 3. Read the session for how the user instructed
the agent, then pick exactly five observations. Tone: constructive; the aim is a
better next session. Include things done well, not only failures.

## Habit catalogue

| Habit | Signal in the session | Better phrasing |
| --- | --- | --- |
| State the goal and the done criterion | Agent stopped early or overbuilt | "Goal: X. Done when: test Y passes." |
| Give the file or path | Agent searched broadly | "In `src/a/b.py`, function `c`..." |
| One task per request | Mixed asks, one half forgotten | Split, or number the items |
| Say what NOT to touch | Unwanted edits | "Do not change the public API." |
| Name constraints once, in a rules file | Same rule repeated 3 times | Move it to `AGENTS.md` or `RULES.toon` |
| Paste the exact error | Paraphrased failure, guesswork | Paste the full message and command |
| Give examples of the desired output | Several format retries | Show one sample row or section |
| Ask for a plan before large work | Large wrong turn | "List the steps first; wait for OK." |
| Use the right model for the job | Costly model on mechanical work | Delegate mechanical parts to a cheap tier |
| Point to evidence sources | Agent assumed facts | "Check git log and the test output." |
| Reset context at topic change | Long drifting thread | Start a new session; carry a short note |
| Verify, do not trust | "Done" accepted without a check | "Run X and show the output." |
| Provide the audience | Wrong tone or depth | "For a non-technical reader, 5 lines." |
| Keep instructions positive and specific | "Don't be verbose" ignored | "Answer in at most 5 bullets." |
| Capture decisions as they happen | Same decision rediscovered | "Add this to MEMORY.toon." |

## Selection procedure

1. Find moments where the agent had to assume, asked a clarifying question,
   redid work, or where the user repeated information.
2. Find moments that worked well and say why.
3. Pick five, ordered by impact on the next session.

## Item format

- **Observation**: what happened, with a concrete moment or short quote.
- **Why it matters**: effect on the output (assumption, rework, cost).
- **Suggestion**: the same request rephrased as an example.

If the same tip appears for the third time, it becomes a rule in a rules file or
a skill update, listed among tomorrow's tasks.
