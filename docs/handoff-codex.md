# Handoff to Codex: onenil's playable season

Written 2026-12-28, about 23:45 UTC, by the planning session. **By the owner's word all Claude Code sessions have stopped; Codex
carries on alone.** This replaces every earlier version. Recheck heads and checks first. Rules: `AGENTS.md` and `CLAUDE.md` in each
repository.

## State

- Goal: onenil milestone #303. Left: three finished pull requests, twelve faults, Gate F's acceptance run (T204, #342), the owner's review.
- onenil `main`: `3ae961e9701214e32394580a2919b776fb9a8a44`, CI green.
- onenil-archaeology `main`: `f5008f6e58033045028a877e65dfa330e2786219`. No open pull request, no run going, nothing it owes.
- openonenil95 (`fd90f731`): the whole source of One-Nil 95, a reading aid. 907 of 945 routines are the same in 96; 96 decides.

## 1. Merge first: three finished pull requests

The owner approved opening and merging them on 2026-12-28. The merge was stopped with everything else, before CI had ended. They merge
cleanly with `main` and with each other, but were not tested together.

| PR | Branch, head | What |
| --- | --- | --- |
| [#613](https://github.com/diegoami/onenil/pull/613) | `task/T204-gate-f-2`, `f0749f24f465952aa344e2e188c67bef8b9c2c02` | the season runner on a slow window, keys recorded by week, two dry matrices, `docs/season/T204.md` |
| [#614](https://github.com/diegoami/onenil/pull/614) | `task/T261-tests-answer-boards`, `5c35023784e195d8cecfad63372851833d38ace9` | tests that hung or failed since #588-#600; `tools/with_originals.sh` |
| [#615](https://github.com/diegoami/onenil/pull/615) | `task/T548-lead-2`, `8010eefece48b16fc9e75671e65296f3a0dfc49a` | keys act nearer to the picture; the team screen stands; R loses no goal; the last red test's row |

When all three are in, run `tools/with_originals.sh` on that `main`: 0 skipped and 0 failed expected. Before, on #614 alone: 1,444 ran,
0 skipped, 1 failed (`t252_keys`, corrected in #615), 400 s with the crates built.

**CI skips the tests that need the original files** (218 of 1,425 when counted); 13 had failed or hung on `main` unseen. Run the command
before every merge. It needs `.cache/One-Nil96`, `.cache/saves`, the font, `.cache/research` = a current checkout of
onenil-archaeology (a stale one gave 9 false failures), and from the Drive `oracle/T704` (`run2/week-37`, `-09`, `-08`,
`after-action-12`), `oracle/T699` (week 30) and `oracle/T619` (call 057). The font is not on the Drive: `font_bytes(path, fetch=True)` in
`docs/desktop-fidelity/mockups/build.py` fetches it to `.cache/T51-font/`. The acceptance run also needs `xvfb`, `libXtst`,
`libxkbcommon-x11-0`, Python with Pillow, and `runs/T704/script.json` from archaeology's `task/T704-active-season` (`dbe53033`).

## 2. Then: twelve faults, chosen by the owner

From the comparison of every place where the original shows, asks or waits: `docs/season/screen-audit.md` and `.tsv` on
`task/T204-screen-audit`, `590d1e05ce8501853d293a6e734895ce7c38bf7f` (331 rows, 47 missing or different). **Work on 1 and on 6-9 had
begun when the sessions were stopped: see section 2a.** The other 35 rows wait until after the acceptance run.

| | Fault | 96 | Seen in the window |
| --- | --- | --- | --- |
| 1 | **Auto player select off: a watched match cannot be played** ("0AB9:7C3F ... not ported"); captain and takers are never asked | `0AB9:B6BD` | yes |
| 2 | Space during play does not open the commentary list | `0AB9:78B7`, `0B53` | yes |
| 3 | R during play shows statistics that wait; the half-time board is then skipped | `0AB9:DB62` | yes |
| 4 | The computer side's "comes on for" line is not shown | `0AB9:ADD0` | by reading |
| 5 | The substitution / no-goalkeeper notice waits for a key; the original goes on by itself | `0AB9:6A7A` | by reading |
| 6 | With several saved games, Y loads the one given at the start; the list exists only behind `--choose-save` | `1B55:03A5` | yes |
| 7 | The start question says New game is not implemented; N opens it | `1B55:0CF2` | yes |
| 8 | Escape at the start question does nothing; the original takes it as No | `1B55:0CF2`, F236 | yes |
| 9 | Two players in a new game: the refusal (O5) is not drawn (`render.rs:1717` returns before row 25) | `1B55:0BA1` | yes |
| 10 | "Your chairman overrules you" is not said when a refused bid is sold all the same | `06E8:36EA`, F208 | by reading |
| 11 | "Match stats" on the team screen shows nothing and swallows the next key | `1998:045C` | yes |
| 12 | F10 in a watched match: a false "not ported" text, and the game does not close | | yes |

Confirm 4, 5 and 10 in the window before fixing. Each fix: a test that fails before, a check in the **real window** with real keys and
pixels (the old checks read the page handed over and missed 15 faults), and no draw or saved byte changed elsewhere. The owner approves
each pull request.

### 2a. Unfinished branches: take over or drop

**`task/T282-window-screens-unfinished`, `f34c3d8a66619c2db7d5169c45560b484cdb90c9`** (from `main` `3ae961e9` with #615 merged in):

- Faults 6 to 9 written; `desktop/faithful/tests/t282_window_screens.rs` passes, 4 of 4, with the originals. The saved-game list was
  compared with archaeology's `runs/T241` model (`records/T282/list-r0001.json`); its order by name is a choice of ours. No game in
  the folder: "Cannot find any saved games". `--choose-save` is as it was.
- **Red**: `tests/original_world.rs`, `league_matching_is_unique_and_a_missing_explicit_dos_save_never_seeds`, line 204 (the commit message
  says 207). Its folder holds two saves, so Y with a missing `--save` now opens the list. The old assertion needs a decision.
- Not done: any check in the real window, a run that shows the tests fail before, formatting, warnings, all other suites.
- Not begun: 10 (`season/src/transfers.rs:325`, `sale()`), 11 (`engine/src/watched_compiled/projections.rs:278`), 12 (a first guess is
  `desktop/faithful/src/week.rs:425`; #595's quit flow is in `controller.rs`).

**`task/T282-match-screens`, `6472fb94f6d1a007de6c136bd86089dcbebe2c69`** (on #615's head `8010eefe`): fault 1 only. Keys reach the `B6BD`
screens (`projections.rs`, `native.rs`, `season/src/lib.rs`, a 9.9 s limit in `watched.rs`). A probe on a new game showed the captain's
screen at kick-off, then goal-kick and corner screens, and the half ran to its end.

- Untested: whether a choice takes effect; penalty and free kick; `C`, Escape, no key, Space; the window itself; that nothing changes
  with the setting on; every gate. `season/tests/t282_takers.rs` is a probe, not a test.
- Faults 2 to 5 not begun. No values stored for a comparison, no start image or keys given to archaeology.

### Fault 1, already read by archaeology

Port from F640 (`B6BD`, `1539`, `5902` run whole, 50 states as drawn), with F357, F328, F263 and F670. The generated graph calls it
(`engine/src/watched_compiled/action_graph.rs:5993`) and stops at `232A:0EC7`.

- Setting: byte `+F6h` of `[DS:D7D2]`. Not 0: the game picks. 0: `B6BD` asks.
- The captain: `15ED` in `1539`, human's side, only with `DS:0D18` not 0 and if the captain cannot play (`4F89`) or is not on places 1 to
  11. Once before kick-off; in play only after a change that takes him off.
- A taker: `5923` in `5902`, at every such set piece, opening on the present one. Corner `5A27` duty 2, penalty `5A70` 3, free kick
  `5AFF` 4 (not if out of range), goal kick `5A9B` 5.
- Keys: arrows round 1 to 11; Home/PgUp and End/PgDn; Return takes him (if he cannot play it closes and keeps the old one); Escape keeps
  the old one; `C` the computer's choice; Insert the other page; Space (takers) the pitch until the next key; F5 print; no key for about
  10 seconds (180 ticks) keeps the old one.
- It runs deep on the stack and may leave other words than F701's model expects.
- **No run of the original has shown the taker screens in a watched match.** To make one [not tried]: driver `runs/T705/run.py` with the
  start image's digest entered; the screens' keys from `runs/T675/settings.py` (hook at `B6BD`); the hooks of `runs/T709/week_chain.py`
  for the unwritten word; Unicorn 2.1.4; `flock .cache/capture.lock`; Drive: `One-Nil96/`, `states/T04/T04-load-r0001.sav`, the start
  image. Three to five hours on one core. Commit onenil's values before reading the run's (`task/T692-blind-weeks` was used for that).
  Give the exact number of arrows: an extra one reaches the match and changes the view.

## 3. Then: the acceptance run

`main` stands still. From one commit of it, as `docs/season/T204.md` says after #613. Compare every week of each reload pair, not only
from week 58. The dry matrix passed twice (`e592121e`, `6b571f29`): Watch off 121 of 121 originals over 126 weeks; Watch on 21 originals
and 37 native over 58; each reload pair equal in every week; new game 5 of 5; the ten new games reach week 4; active season 44 of 44.
After it the review prompt on #303; the owner runs the review.

## Open and not explained

- One watched run elsewhere differed from week 25 on. Not reproduced. A Down key landing in play changes the view and with it the match,
  as in the original (F634); that is a possible cause, not a proven one.
- #548 (1-2, then 1-1 after R): not reproduced in 127 matches. The statistics that wait after R (fault 3) also show the half-time score;
  that may be what was seen.
- #612, the missing palette, is Codex's own (#616). Not reached in the window by anyone: cup draws, contract and trial questions, bids for one's own players,
  the dismissal.
- Not compared with the original: a whole week at the fastest speed, watched extra time in a new game.

## The owner's rules

- Ask before opening a pull request or an issue, or closing one. Approved so far: merging #613, #614 and #615, and fixing the twelve.
- Merge commits pinned to the full head. Never `git stash`, force-push or rewrite `main`. Name every path in `git add`.
- No byte of the original in git; no player's name in records or tests.
- Decisions O1-O16: onenil `docs/playable-season.md`.
- Never merge archaeology's `task/T629-decision-screens` or `task/T672-week-answers`.

## The stopped sessions

| Session | Last work | Left behind |
| --- | --- | --- |
| Planning, `session_01DzM9LPcAZu3M1XLXV148Tx` | this file | nothing |
| Lane M, `session_01DzM9LN21ELdUF2eNKJMkfN` | the screen audit; was given faults 1-5 | `task/T282-match-screens`, unfinished; a script that drives the window and reads its pixels only in its container |
| Lane E, `session_01DzM9LNJWQVRjmsibyhoc6h` | #615; was given faults 6-12 | `task/T282-window-screens-unfinished`; only scratch scripts in its container |
| Gate A, `session_01DzM9LQbGXKRR7Uw9nd63p9` | #613, #614 | `task/T241-entry-sort-unfinished` (`b67d6896`, an old commit, superseded); private oracle files T168-T254 only in its container, no test needs them |
| Archaeology, `session_01DzM9LPA4wC325BoatnqKgS` | F696's note, PR 1085 | nothing started; a worker's checkout (T267) reports unpushed work, all of T709 was said to be pushed |

`task/T692-blind-weeks` (`91185107`) holds values stored before the original's were read: a record, never a pull request.
