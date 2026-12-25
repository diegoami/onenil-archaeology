# Handoff: the playable season, for a session in another tool

Written 2026-12-25, about 07:35 UTC, by the planning session of onenil and onenil-archaeology. Heads and checks move:
recheck them first. Read `AGENTS.md` and `CLAUDE.md` in both repositories; their rules hold for every client.

## Where it stands

- **Goal**: onenil milestone #303, a playable season. Only Gate F is left (T204, #342), then a review the owner runs.
- **onenil** `main` is `ad5362acdea4bd1ac17d663d98f7339240e1f5fd`, CI green, no open PR.
- **onenil-archaeology** `main` is `50b9a916` at 09:03 UTC, with F701. In its queue: PR 1081
  (F698), then `task/T709-way-a-writer` (`2c52241b`: the mouse poll, seen twice, and delay 0). No run of the original is going.
- **Shipped save**: 58 weeks run in the real window with Watch match on and off. Watch off, 126 weeks: all 121 weeks that
  have a row of the original equal it. Watch on: 21 of 58 weeks were also played by the original, all equal
  (`career-r0004`; week 27 has no match). Week 31 was the last of the sample: 246,688 draws,
  `294c0cdf`, archaeology `task/T705-weeks-T279` at `38d259c9`.
- **New games with Watch on are not right yet** (next section). It is the one known fault in the match calculation.

## The open fault: `0AB9:1AE2`'s unwritten word (T709, T252)

`1AE2` reads a stack word it has not written when a man's byte has 20h and the flag at `D1CE` is 0. `main` refuses there
("0AB9:7C3F"), so about half of new games would stop somewhere in a watched first season [derived: a sweep]. The fix is
on onenil `task/T252-newgame-frame-word`, `90d57c994092494cd7e398752197bec5999c743c` at 07:53 UTC; it still refuses at the returns
`27CE`, `2BDF` and `2F4C`.

Week 1 of five new games was played by the original and compared with values onenil had committed beforehand
(`task/T692-blind-weeks`, `records/T709/`):

| Game | Original: draws, image | onenil |
| --- | --- | --- |
| m = 6 | 192,623, `bc173639` | equal, blind (its way-A `2BDF` word differs, without a consequence in that week) |
| m = 93 | 182,705, `c9e1ad47` | blind value differed; equal once the original's `3E70h` is put in at the one `2BDF` entry |
| m = 176 | 201,008, `e795475f` | blind value differed; equal with the depth and the `2BDF` way-A rule below (experiment) |
| m = 1 | 177,340, `0fddc825` (`task/T709-unwritten-word`, `7c869e8b`) | equal, blind (`records/T709/native-newgame-week1-r0004.json`) |
| m = 2 | 194,467, `098b379b` (the same branch, `eda5798a`) | equal, blind |

The original's logs: archaeology `task/T709-weeks-T267`, `381f89e906fc5279b658058776ba362c555268e9`, `runs/T709/`.

What is known:

1. **Depth.** The stack at the entry of `7C3F` is, against the first half: second half -6, both halves of extra time +4
   (`runs/T709/DEPTH.md`, `task/T709-depth-T268`, `f7cb28d5`). With -6 built in, the 57 committed watched weeks and
   m = 1, 2, 6 stay as they were. All of it is on the branch (`91c7fd1f`). Watched extra time was not measured.
2. **`27CE`, and `2BDF` by way B** (`2CA5`, `3DC0`): onenil's values fit the original's
   where compared: lane M
   reports all 4,515 match entries of m = 6 equal in caller, draw and word. **`2F4C`**
   (m = 176, twice) and **`48C3`** (m = 6) are right once the depth is applied.
3. **`2BDF` by way A** (`5D50`, `5DB7`, `734F`): the word is the slot's address + 34 in all four entries seen (m = 93 once,
   m = 176 twice, m = 6 once). **The writer is the mouse poll**
   (`task/T709-weeks-T267`, `6a4db3e8`, `writers-m93-e0287-r0001.json`): `24BC:0259` pushes the BP of `24BC:098F` (`INT 33h`),
   called through `1998:00D6` and `0AB9:79ED` from `7B4B`, at the end of each turn of `7A02`'s loop, so before every `5D4D` [by
   listing]. It does not hold (a) at **delay 0** of the watched match, its **fastest** speed (`[D7D2]+2`, F634: 0 to 30; Left
   raises the delay, Right lowers it, so holding Right reaches it): the poll is skipped; (b) without a mouse driver (`DS:F918+7` is 0). An older word then stands. With slot + 34 for way A only,
   m = 93, 176 and 6 equal the original.
   - The rule: slot + 34 when the delay is above 0, otherwise the engine's own older word. [confirmed] at delay 0 for the first
     way-A entry of m = 93: `010Bh`, equal and blind (archaeology `9b7c5397`, `runs/T709/delay0-m93-r0001.json`; onenil
     `task/T692-blind-weeks`, `91185107`). A whole week at delay 0 was not played by the original.
   - **O16, the owner, 2026-12-25: onenil always assumes a mouse is present**, as in every run of the original here. To be
     recorded in onenil's `docs/playable-season.md` on the T252 branch.
   - The owner had the fix finished here: at 08:25 UTC lane M was given `41F8`, way A and the full gates, and archaeology the
     run at delay 0. Check both branches before doing any of it again.
   - Not checked: another path reaching the slot between `7B53` and `5D4D`.
4. **`41F8` is wrong in one case, on `main` too.** `unset_word` (`engine/src/watched_compiled/compiled.rs`) always writes the
   code segment there. In m = 2, entry 1606 (draw 164,754), the original has `0004h`: by the listing the segment is pushed
   only by the call of `1F33` at `41C3`, skipped when `DS:CF54` is not 0; then the slot holds the result
   of the draw just made at `41A8`, as for `1C00` [confirmed by the run of m = 2: `random(5)` gave 4; F701 at `65fa9065`]. No consequence in
   that week, but it can have one elsewhere. Fix: the segment only when `CF54` is 0, else the draw. Lane M was told at 08:03.

Next: port way A as a rule and not as a typed number, correct `41F8`, finish the depth, run m = 1, 2, 6, 93 and
176 again against the records, then let the three returns through. The branch also holds the dismissal fix for every club (T712, F702).

## Branches not on onenil's `main`

| Branch | Last head seen | What |
| --- | --- | --- |
| `task/T252-newgame-frame-word` | `7224dc9ebc3d6963de37b1716baadae4344098c3` (08:54 UTC): **the finished fix**, all callers of T709 let through; full gates pass, the five new games equal the original (committed test), the 57 career weeks unchanged, week 1 of 200 new games stops nowhere; 40 seasons (1,914 weeks, 696 watched matches) stop only at `0AB9:D29E`, in 13 games, where a player would change the line-up. PR asked of the owner at 09:23. Before: | above, now with the second half's depth; extra time's +4 in; see the lane's report |
| `task/T250-gaps` | `da9e26b8` | list of events after a match, second leg's line, saved match view, weekly statement, Space on the histories, week 58's question, the pages brought up to date. Local gates passed on this head; merges cleanly with `ad5362ac`, not gated on that merge. **Has a gap, see the lane's report** |
| `task/T204-newgames` | `35dc50b0` | the acceptance run's draft with ten new games; holds `ad5362ac` |
| `task/T692-blind-weeks` | `91185107` | onenil's values stored before the original's; a record, never a PR |

Older unmerged branches are not part of this work. Each lane was asked at 07:30 UTC to finish its step, push, and report;
their reports go in the section at the end.

## What is left, in order

1. The T252 fix, `task/T250-gaps` (with its view-key gap fixed), then `task/T204-newgames`: a PR each, after the owner's yes.
2. One formatting commit (`cargo fmt` in `campaign`, `season`, `desktop`), its own PR. It meets the open Done-when line of
   #338, #339, #340 and #511.
3. Gate F's acceptance run from one commit of `main`: every command and pass condition is in `docs/season/T204.md` on
   `task/T204-newgames`. Dry-run the ten new games first.
4. The milestone review's prompt on #303. The owner runs the review; no session does.

Smaller: F698 and F701 are archaeology's PRs above. Known and not built: printing with F5, the DOS error bar for a missing season file.

## Rules the owner set for this work

- Ask the owner before opening any PR, creating or closing an issue. Each new piece needs its own yes.
- Merge with a merge commit pinned to the full head sha, after CI is green.
- Never `git stash`, force-push or rewrite `main`. Name every path in `git add`.
- No byte of the original game in git; no player names in records or tests (place or id).
- Run onenil's CI gates locally before pushing (`CLAUDE.md` rule 10).
- onenil commits its values before the original's result is read. Keep that order for any further run.
- The owner's answers O1-O15 are in onenil `docs/playable-season.md`.
- The owner's email address stays private.

## What a machine needs

- The private files in `.cache/` of each checkout (`python3 tools/artifacts.py pull`, rclone remote `onenildrive`); see
  `docs/artifacts.md`. Without them the comparisons cannot run, and tests that need them may skip.
- On the Drive (read 2026-12-25 07:55 UTC): the originals and `.cache/saves`, and under `oracle/` the images the runs used;
  the watched weeks are in `oracle/T705`, the new games are in `oracle/T709`. Not there: the end images of
  T705's weeks 40 and 57 (digests are in git), the writer replays (no snapshots), images of T690, T691, T694, T696 and T711.
- Rust for onenil, Xvfb for the window runs. Runs of the original: `docs/environment.md` here.
- GitHub may call a branch "dirty" when it has several merge bases although git merges it cleanly; merging `main` plainly
  into the branch cured it on #539.

## Reports from the lanes

**Archaeology** (runs with their resume commands, branches with full heads, what F698 and F701 need, what exists only in a
container): https://github.com/diegoami/onenil-archaeology/issues/1#issuecomment-8059907623, edited as results land.

**Window lane** (`task/T250-gaps`, `da9e26b8b77e090d5f37b681636a1de950bcd327`), 07:41 UTC:

- **Gap, left for you by the owner's decision of 2026-12-25; fix it before this branch's PR**: in a live watched match Up and Down go to the engine and return before the window's `turn_view`
  (`desktop/faithful/src/controller.rs`, the `is_live()` block), so by reading the picture keeps its view. Stepping the views
  works only on a playback already computed, which is all the test covers. Fix: call `turn_view` there too, with a test. The
  commit text and "Where it stands" in `docs/season/T250.md` claim more than this.
- Passed on that head: warnings-as-errors checks of all four crates; release tests of `campaign`, `season` and
  `desktop/faithful`; the raster and `egui` builds; `check_originals.py` (its data-segment part skipped). Not run: engine
  tests (engine untouched), CI's Python checks, CI.
- Unverified: whether a view chosen in a live match reaches the saved file; the statement's place among the week's boxes;
  week 58's page order (T714) is tested as an order only, not against a run.
- New for the player: one more key a week, at the statement, as in the original.
- Formatting commit: only `cargo fmt --manifest-path <crate>/Cargo.toml` for `campaign`, `season`, `desktop/faithful`, from
  `main` after the other branches are in. On this head `--check` shows differences in `campaign` and `desktop/faithful` only.
- Page comparisons need `.cache/One-Nil96/{1-0.EXE,1-0.PAL,SAVE1.1-0,ENGL-95.DAT}` and `.cache/saves/*`. **Without the
  variables or files the tests skip and still say ok**:

```bash
ONENIL_ORIGINALS=$PWD/.cache ONENIL_EXE=$PWD/.cache/One-Nil96/1-0.EXE ONENIL_RESEARCH=<archaeology checkout> \
  cargo test --manifest-path desktop/faithful/Cargo.toml --release --locked
```

  The raster build also needs `ONENIL_DESKTOP_FONT` (`.cache/T51-font/PxPlus_IBM_VGA_8x16.ttf`, fetched by
  `docs/desktop-fidelity/mockups/build.py`).

**Main lane** (`task/T204-newgames`, `35dc50b079af136fbd242f9ad049ad3ef0c5d2f3`), 08:19 UTC; the tests below ran on `67235b54`,
which lacks only week 31's row and the counts in the draft. It holds `main` `ad5362ac` and differs
from it only in the window runner, `docs/season/T204.md` and `records/T204/watched-original.json`. Tests of `season`, `campaign`
and `desktop/faithful`, warnings as errors, the raster build and `check_originals.py` passed. The active season replayed at this
head: 44 of 44 weeks equal the original's. Outstanding: the ten new games, which wait for the T252 fix.

Nothing of the acceptance run was started. `docs/season/T204.md` on that branch has the runner's command and the pass
conditions; build first with
`cargo build --release --locked --features "egui,software,raster" --bin onenil-desktop` in `desktop/faithful`. Use a fresh
`--work` for each run; `--resume` continues a stopped one; records are never overwritten. Digests from the dry runs:

| Run | Arguments | Expected week images (first 16 digits) | Time |
| --- | --- | --- | --- |
| `off`, `off-reload` | `--weeks 126`, with `--reload-at 30` | 4 `8d326ad475b8904a`, 30 `a32cbb3786374296`, 58 `8a08d8fba48fdd5d`, 126 `0bd05f635c548479` | under 4 min each |
| `on`, `on-reload` | `--watch`, with `--reload-at 30` | 4 `7cc8b1ba31e50ff2`, 30 `b30acb0137639b97`, 58 `19d3c2c1500b376d` | about 7 min each |
| `newgame` | `--new-game --weeks 4` | 0-4 `b23bfd1e72ff1c9d` `e502e5b54a4eb8ae` `6fa552955566c2d9` `030a77c932ba4186` `d6b4cea16c728893` | not measured |
| `newgame-MM`, ten | `--new-game --watch --clocks 12:MM,10:MM --club C --weeks 4` | none; reaches week 4, nothing refused | not measured |
| `active` | the script player, 44 weeks | 44 `ea6952b05d7a2465` | not measured |

- **The dry runs were made on builds before #537-#542**, and `task/T250-gaps` adds a statement screen with one more key a
  week. Whether the runner answers that screen has not been tried: dry-run it once both branches are on `main`.
- Watched weeks still without a run of the original: 11-13, 15-19, 21, 23-26, 28-30, 32-33, 35-39, 41-45, 47-53, 55, 58. A row goes
  into `watched-original.json` only if it equals `career-r0004`.
- T204's open Done-when lines: the real-window records (1, 2), the review prompt on #303 (3), formatting (4). The status in
  `docs/playable-season.md` is not updated.
- After a stopped week the runner's message may name the wrong reason ("outside the desktop feasibility slice"); the window's
  log printed beside it names the real one.
- No CI and no engine tests have run on this head.

**Engine lane** (lane M), 08:25 UTC: the full report, with commands and input paths, is `docs/handoff/lane-m.md` on onenil
`task/handoff-lane-m`, `5b05ccf95d7d021a4dbe9d5b73c4f58110d0aed2`; `way-a-experiment.patch` beside it is the experiment above.
It was written before the owner had the fix finished (O16): the branch is now at `7224dc9e`, see the table. Not verified there:
a watched extra time against the original, and the end of a week at delay 0.

- `task/T252-newgame-frame-word`, `91c7fd1f2687156036cb8571eb9a31469f60a5cf`: holds `main`, the dismissal rule and the depth of
  all four halves. Passed on that head: engine formatting, warnings as errors and release tests in all four crates. Not run on
  it: the sweeps of new games (last on `6bf94f09`).
- Still refused there: `27CE`, `2BDF`, `2F4C`, and `497A`, `82DA`, `8302`, `8256`, which no run has met.
