# Handover: running the original in a cloud session, and the task loop

Written 2026-12-13 for the next session (a cloud session of this repository). The main session runs rule 19: keep going between tasks.

## DOSBox-X IS available: install it, do not give up

A cloud session can run the original. Do this once per session (root, the network allows Ubuntu's mirror):

```bash
apt-get install -y dosbox-x xdotool
dosbox-x --version        # must say 2024.03.01, the version runtime/driver/driver.py requires
which Xvfb xvfb-run       # already present
```

- The game's files are in `.cache/One-Nil96/` (the cache is ~100 MB here). If `.cache` is missing, `python3 tools/artifacts.py pull` copies them from the owner's Drive through the rclone remote `onenildrive`, which works in the cloud session (`rclone lsf onenildrive:` lists it). The Drive holds only the early savestates (`states/T04`, `T05`, `T10`, `t100`); every later task savestate and game save was lost (docs/artifacts.md), so **craft saves** instead (below).
- Take the capture lock for every run (CLAUDE.md rule 18): `flock .cache/capture.lock python3 -B ...`.
- Stop only processes you started, by PID.

## Two ways to drive it

1. **`runtime/driver/manual_session.py`** (the authenticated manual sessions of T42 ... T61): `--run --out <dir> --save <save>` reads one JSON command per line on stdin (`{"id":"S001-x","keys":["y"],"wait":1}`, `{"finish":true}`), captures a screenshot and the decoded screen text after each. Drive it from a FIFO held open by `sleep 86400 > fifo`. It needs `git status --porcelain -- runtime/driver` to be clean. Keys sent in one command can be dropped: send menu walks one `Down` per command and read `highlighted` before pressing Return.
2. **`runs/T245/run.py`**: a standalone script on `driver.Driver` (route + screenshots, no per-step records). Use it as the pattern for a one-off experiment. `python3 -B runs/T245/run.py .cache/One-Nil96/SAVE1.1-0 <out dir>`.

**Known harness fault:** the driver reads screens through an emulator savestate, and DOSBox-X aborts (exit -6) at the first savestate after the seasonal history viewer has been opened (4 of 4 runs). After that moment take screenshots only (`d._hostkey('p')`, the png lands in `d.workdir/'cap'`, see `run.py`) and look at them with the Read tool (it shows images). A file handle left open by the viewer's open test is a candidate cause; unchecked.

## Crafting a save (how a run reaches a late state)

A saved game is 194,426 bytes in 28 blocks (`tools/data/save.py`). Byte 0 of the week-state record `[DS:D7D2]` is at file offset **144042**; the shipped `SAVE1.1-0` has week 0, season 1. Setting it to `0x39` and loading the file makes PLAY NEXT GAME (then two keys) ask F240's question `Do you want to save the full seasonal information`; `y` writes `SAVE1.95`, runs the new season, and creates the first history record. Edit saves in a scratch file (never commit a save: rule 14, only digests) and pass it with `--save`.

## State of the project (end of this session)

- Merged: T243 (F240), T244 (F241), T245 (a run: the viewer returns to the current game), T246 (F242): **why** it returns: `DS:D731` lies inside the 82-byte path record `DS:D6EC` that `1B55:7A5D` and `1B55:7991` put back; the viewer saves the current game over its own file when it opens (`0DE2`) and loads that file when it ends; an edited run (the season byte of `SAVE1.1-0` changed on the host after the viewer opened) shows the final load reading that file. F240 item 3.9 and F241 item 6 were corrected (T243's and T244's models too).
- T247 (F243): on a missing seasonal file (the answer `n`) the open goes `232A:1250` -> `24BC:1341` -> `10A4` (DOS 3Dh, mode 2); a failure other than `0x98` prints the red bar `ERROR: SAVE1.95 not found` (`0E82`, `066F`, attribute `0x4F`, a key), then F241's notice (a second key), and the key code left in `DS:DE88` decides the list: Escape ends it, any other key redraws it. Table of 12 DOS error texts read.
- T248 (F244, issue #542): the viewer's six items are the game's own screens on the seasonal game (dispatch `0006:160A-1687`; the item that was run stays highlighted); the flag `DS:8606` has two readers: the club browser `0006:07A1` (no job offer, no `apply for job` legend, Return inert in mode 5) and the squad screen `01EF:0F98` (`AD43` mode 0 for every club). Two runs on a mid-season game (T61 `pre-league28` with the week byte `0x39`): 21 identical screenshots; item 1's table equals the one decoded from the file. Route and helper: `runs/T248/run.py` (any mid-season save as argument; the saves are in `.cache/T59..T61-*-game-saves-r0001.tar.gz`).
- T249 (F245, issue #544): a second season's end on the game T248's route leaves: the list holds two records (year words 1998 and 1997, the newer first), the cursor stops at both ends (Down, Down, Up, Up), Return opens `SAVE1.96` (newer) or `SAVE1.95` (older; its screens equal T248's byte for byte); `SAVE1.96` is the game a week back. Route: `runs/T249/run.py <game file after a first season> <its SAVE1.95> <out>`; the game file after a first season is what T248's run leaves in its game directory (`/tmp/solo-run-t248/game/SAVE1.1-0`, copied before the next run).
- T250 (F246, issue #546): the history list's page is drawn by `0006:17DC`: the year `Y/Z` (year less 3, `/`, year less 2 modulo 100) at (1, 74); the cups' fields at rows 13, 12, 6, 7, 8 (kinds 3, 4, 6, 7, 8; kind 5 never) in the columns 41 (byte `2k-6`, under `Runner-up`) and 23 (byte `2k-5`, under `Winner`); the leagues' rows 17 ... 21 (label at column 5, clubs at 23, 41, 59); a field is 15 dashes in colour 9 under the club's name in the colour of its byte (white for the own club); the own-club block (field at (4, 59), the place ending on column 76 on the row 17 + level, the rounds under `Own best`) is drawn only when the manager's entry (`+0x20 + 9 m`) names a club. Checked cell by cell on nine screenshots of eight crafted history records (`runs/T250/spec.py`, plain numbers; the pre-league28 save, `y`, Down to `Seasonal history`, Return, Down for each record): `runs/T250/run.py <save> <out>`. **F182 item 5 and the list disagree on which byte of a cup is the winner (open).**
- T251 (F247, issue #548): the 30-record limit: with a block of thirty crafted records (`runs/T251/spec.py`, years 1996 ... 1967) and the week byte `0x39`, the first season's end (`06E8:26C3`) leaves the block with the new record first (year 1997 = season counter 2 + `DS:DCDA`, 1995) and the old records 1 ... 29 one place on; the thirtieth is gone (digests read from the emulator's memory through the far pointer `DS:DCBC`); the list shows them at positions 1, 2, 29, 30 and stops at 30. `runs/T251/run.py <save> <out>`.
- Tools learned: `runs/T246/run.py` reads the files of the game directory at every step (`d.game_dir`, sizes, digests, change times) and can edit one on the host between two keys; `runs/T246/check.py` has a PNG reader (`pixels`, `differing_cells`) to compare two screenshots by text cell. The emulator-run records keep digests, week/season bytes and change times, never save bytes.
- T252 (F248, issue #555): the writer of `SAVE1.1-0` after the new season's screens is the **auto save**: main menu Return on row 1 (`0006:1CF5-1D38`) advances the week (`01EF:4D08`) when there is one human or it is the second manager's turn, then with the setting `Auto save game` (`+0xF4`) not 0 pushes the key `0xCF` (`232A:0783` -> `24BC:0C81`, the type-ahead queue of ten at `DS:DE8E/DE90`); `24BC:0C17` takes a queued key before the keyboard; `0xCF` is the save (`1B55:0DE2`, F239). Four runs (`runs/T252/run.py <save> <out> <0|1>`, files polled every 0.1 s): with 1 the game file is written once after the advance (week 0, season 2), with 0 only by the viewer at the list's Return.
- T253 (F249, issue #557): the DOS layer's three unread routines: `26B8:00A7` is `MsDos` = `Intr(0x21)` (the interrupt number written into `cs:00E2`, the operand of the `int` at `00E1`; the record AX BX CX DX BP SI DI DS ES + flags), `24BC:0802` is `Str(n:0, s)` (`Dos error <n>` for codes outside the table), `24BC:0784` asks `<message>? (Y/N)` in attribute `DS:A335` (14) and takes Escape/N/Y; run: the game folder mounted read-only (`mount c <dir> -ro`): the game opens its files for read and write, so two `ERROR: File access denied` bars before the title (`1-0.TFN`, `1-0.PAL`), a third on a load (`y`), then `try again? (Y/N)` (`y` the bar again, `n` ends the program). `runs/T253/run.py <save> <out>`. The `Y/N` letters of a question row blink.
- Open: the viewer's six menu routines (unread); what differs between the autosave's file and the viewer's later save (F248 limit); the DOS layer's `101C`, `0FD6`, `10A4`'s retry paths for codes other than 2 and 5 (read, not run), the path splitter `24BC:14EE`.
- Milestones awaiting the owner's review (each issue lists its PRs and ends with the review prompt): #550 (T180-T195: the new-season head, the computer clubs' squads and market), #551 (T196-T214: the weekly play, the statement, the scout), #552 (T215-T241: the screens and the new-game prompts), #553 (T242-T251: the seasonal save and history). #377 and #397 are reviewed (their findings #378-#386, #398-#404 are closed).
- The next issue or PR number after #558 (T253's PR) is #559 (one counter).

## The task loop (every task)

Issue (label `task`) -> `docs/tasks/T<nn>.md` and an index line in `docs/tasks/README.md` -> `runs/T<nn>/check.py` (`--check`, `--record`; a record is immutable once committed) -> `tests/static/test_<unique>.py` -> `findings/F<nn>.md` (the rule, the evidence, limits; every behaviour claim tagged `[confirmed]`, `[derived]` or `[designed]`) -> the CI line after the previous task's in `.github/workflows/ci.yml`. Templates: `runs/T243`, `runs/T244`, `runs/T245`.

Gates before pushing: the checker; the task's tests; a mutation probe of the checker with zero survivors (fix survivors with tests or by simplifying the model); `python3 -B tools/static/weekgraph.py --check` (a finding that names a read routine's `seg:addr` makes it "cited": regenerate with `python3 -B tools/static/weekgraph.py` and commit `static/1-0-exe/week-graph.tsv` and `week.md`; never write the address of a routine you did not read); `python3 -B tools/check_originals.py`; `python3 -B -m pytest -q tests/static -p no:cacheprovider` (about 5 minutes: run in the background and wait by PID); `python3 -B -m pytest --collect-only -q tests -p no:cacheprovider`; the task's check and tests with `.cache` moved aside (`mv .cache .cache.aside` ... `mv .cache.aside .cache`).

Then: `git add` by explicit path (never `-A`), commit (trailers below), push `claude/festive-ritchie-59lhbu`, open the PR with `gh api repos/diegoami/onenil-archaeology/pulls --input pr.json` (only REST works; GraphQL and `gh pr` are blocked), poll `gh api repos/diegoami/onenil-archaeology/commits/<sha>/check-runs` until 2 runs are complete and none failed (about 40 minutes; run the poller in the background, wait with `for i in $(seq 1 58); do kill -0 PID 2>/dev/null || break; sleep 10; done` and always pass `timeout: 595000`; a worker restart kills it, restart it), merge pinned: `gh api -X PUT .../pulls/N/merge -f merge_method=merge -f sha=<40 characters>`, reset: `git fetch -q origin main && git checkout -q -B claude/festive-ritchie-59lhbu origin/main && git push -q -u origin claude/festive-ritchie-59lhbu`, close the issue (`-X PATCH .../issues/N -f state=closed`), and post a checkpoint comment on issue #1.

Trailers: commits end with `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and `Claude-Session: <the session url>`; PR bodies end with the Claude Code line and the session URL; GitHub comments end with `---` and `_Generated by [Claude Code](https://claude.ai/code)_`. No model name anywhere else.

Rules that bite: rule 14 (no original game bytes in git: records hold digests, counts and decoded values; screenshots of the rendered screens are committed as in the earlier sessions), rule 13 (records are immutable), no `git stash`, no force-push, never weaken a Done-when. Issues and PRs share one counter.

## Candidates, now that runs are possible

1. (done, T248) The viewer's items. Left over: `01EF:48DB` (the cup results screen), `0AB9:AD43` (the squad screen's modes 0 and 2), `0006:01D0` (the job application), `1B55:4119` (Return in the fixture list: the watch of a game), `1B55:3108` (Insert).
2. (done, T247)
3. (done, T250) The history list's drawing.
4. Other unwitnessed rules on crafted saves: the 30-record limit (done, T251; the second record: done, T249); the writer of `SAVE1.1-0` after the new season's screens (done, T252: the auto save).
5. Unread: the league loader `1B55:0730` (read in part: F03, F160, F234), the rest of the DOS layer (`24BC:101C` and `0FD6` are cited by F243; `26B8:00A7` done, T253), the path splitter `24BC:14EE` (its two stores only: F242), T248's leftovers.
6. A small follow-up: F239's note that the T43 `MANUAL.1-0` files might also come from a new-game save path.

Do not stop for lack of an emulator: install it as above. Stop only for an owner decision, a milestone review, or a real blocker.
