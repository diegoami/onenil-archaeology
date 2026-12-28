# Status for the Codex sessions: onenil's playable season

Written 2026-12-28, about 23:35 UTC, by the planning session. It replaces the handoff of 2026-12-25. Heads move: recheck them.
Rules: `AGENTS.md` and `CLAUDE.md` in each repository.

## Where it stands

- Goal: onenil milestone #303. Left are twelve window and match faults, Gate F's acceptance run (T204, #342) and the owner's review.
- onenil `main` was `3ae961e9701214e32394580a2919b776fb9a8a44`, CI green. Three pull requests are open and are merged by the planning
  session when their checks pass:
  - #613 `task/T204-gate-f-2`: the season runner on a slow window, keys recorded by week, the dry matrix
  - #614 `task/T261-tests-answer-boards`: tests that had hung or failed since #588-#600, and `tools/with_originals.sh`
  - #615 `task/T548-lead-2`: keys act nearer to the picture, the team screen stands, R loses no goal
- The dry matrix passed twice, on `e592121e` and `6b571f29`. It is not the acceptance run.
- **CI skips the tests that need the original files** (218 of 1,425 when counted). Thirteen had failed or hung on `main` without CI
  saying so.
- Every place where the original shows, asks or waits was compared with the window: `docs/season/screen-audit.md` and `.tsv` on
  `task/T204-screen-audit` (`590d1e05`), 331 rows, 47 missing or different. Cup draws, contract and trial questions, bids for one's own
  players and the dismissal were not reached in the window.

## Who works on what

Claude Code cloud sessions. The ids are for the owner; other tools cannot message them. Their work shows on the branches.

| Session | Works on | Branch |
| --- | --- | --- |
| Planning, `session_01DzM9LPcAZu3M1XLXV148Tx` | order, pull requests, merges, the owner's decisions | this file |
| Lane M, `session_01DzM9LN21ELdUF2eNKJMkfN` | watched match: captain and takers with Auto player select off (`0AB9:B6BD`), Space in play, R in play, "comes on for", the timed notices | `task/T282-match-screens` |
| Lane E, `session_01DzM9LNJWQVRjmsibyhoc6h` | window: list of saved games, start question, two-player refusal, "Your chairman overrules you", Match stats, F10 in a match | `task/T282-window-screens` |
| Gate A, `session_01DzM9LQbGXKRR7Uw9nd63p9` | the season runner, all tests with originals, then the acceptance run | `task/T204-gate-f-2`, `task/T261-tests-answer-boards` |
| Archaeology, `session_01DzM9LPA4wC325BoatnqKgS` | asked for one run of the original with Auto player select off | none yet |

The two `T282` branches start when #615 is on `main`; they may not exist yet.

## Order from here

1. #613, #614, #615.
2. The twelve faults, then their pull requests, each after the owner's yes.
3. **`main` stands still.** Gate A makes the acceptance run from one commit of it (`docs/season/T204.md`).
4. The review prompt on #303, and the owner's review.

The other 35 audit rows wait until after the acceptance run.
