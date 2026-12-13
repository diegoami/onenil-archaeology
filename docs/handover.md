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

- Merged: T243 (F240), T244 (F241). T245 (this branch, if merged): a run of the original showing that **the seasonal history viewer returns to the current game** after two Escapes (`SEASON 1995/96`, same money, same next opponent), contradicting the static reading of F241 (`DS:D731` is not restored in the cited code). F241's limits are amended. Open: why (the viewer's six menu routines are unread; the DOS handle).
- The next issue or PR number after #536 is #537 (one counter).

## The task loop (every task)

Issue (label `task`) -> `docs/tasks/T<nn>.md` and an index line in `docs/tasks/README.md` -> `runs/T<nn>/check.py` (`--check`, `--record`; a record is immutable once committed) -> `tests/static/test_<unique>.py` -> `findings/F<nn>.md` (the rule, the evidence, limits; every behaviour claim tagged `[confirmed]`, `[derived]` or `[designed]`) -> the CI line after the previous task's in `.github/workflows/ci.yml`. Templates: `runs/T243`, `runs/T244`, `runs/T245`.

Gates before pushing: the checker; the task's tests; a mutation probe of the checker with zero survivors (fix survivors with tests or by simplifying the model); `python3 -B tools/static/weekgraph.py --check` (a finding that names a read routine's `seg:addr` makes it "cited": regenerate with `python3 -B tools/static/weekgraph.py` and commit `static/1-0-exe/week-graph.tsv` and `week.md`; never write the address of a routine you did not read); `python3 -B tools/check_originals.py`; `python3 -B -m pytest -q tests/static -p no:cacheprovider` (about 5 minutes: run in the background and wait by PID); `python3 -B -m pytest --collect-only -q tests -p no:cacheprovider`; the task's check and tests with `.cache` moved aside (`mv .cache .cache.aside` ... `mv .cache.aside .cache`).

Then: `git add` by explicit path (never `-A`), commit (trailers below), push `claude/festive-ritchie-59lhbu`, open the PR with `gh api repos/diegoami/onenil-archaeology/pulls --input pr.json` (only REST works; GraphQL and `gh pr` are blocked), poll `gh api repos/diegoami/onenil-archaeology/commits/<sha>/check-runs` until 2 runs are complete and none failed (about 40 minutes; run the poller in the background, wait with `for i in $(seq 1 58); do kill -0 PID 2>/dev/null || break; sleep 10; done` and always pass `timeout: 595000`; a worker restart kills it, restart it), merge pinned: `gh api -X PUT .../pulls/N/merge -f merge_method=merge -f sha=<40 characters>`, reset: `git fetch -q origin main && git checkout -q -B claude/festive-ritchie-59lhbu origin/main && git push -q -u origin claude/festive-ritchie-59lhbu`, close the issue (`-X PATCH .../issues/N -f state=closed`), and post a checkpoint comment on issue #1.

Trailers: commits end with `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and `Claude-Session: <the session url>`; PR bodies end with the Claude Code line and the session URL; GitHub comments end with `---` and `_Generated by [Claude Code](https://claude.ai/code)_`. No model name anywhere else.

Rules that bite: rule 14 (no original game bytes in git: records hold digests, counts and decoded values; screenshots of the rendered screens are committed as in the earlier sessions), rule 13 (records are immutable), no `git stash`, no force-push, never weaken a Done-when. Issues and PRs share one counter.

## Candidates, now that runs are possible

1. Read the viewer's six menu routines (`01EF:4743`, `48DB`, `1D7A`, `0006:07A1`, `0F7B`) and explain the return of the current game; run the viewer's items (League tables, Cup results, Fixture list, Statistics, Player/team history, Squads) on the crafted game.
2. The history list's drawing (`DS:8324`, `0006:17DC`): the layout is witnessed by T61 r0002/r0004 and the crafted run; the names come from game bytes, so only layout and the record's fields can be checked.
3. Answer `n` to the season-end question on a crafted save, then open the history viewer: expect `Cannot find seasonal info for this year...` (F241 item 5.2, unwitnessed).
4. Wait through the weeks of a real season on a crafted save to witness other unwitnessed rules in the listing: the `n` branch of any question, the second history record, the 30-record limit.
5. Unread: the path splitter `24BC:14EE`, the league loader `1B55:0730`, the DOS layer (`24BC:10A4`, `101C`, `0FD6`).
6. A small follow-up: F239's note that the T43 `MANUAL.1-0` files might also come from a new-game save path.

Do not stop for lack of an emulator: install it as above. Stop only for an owner decision, a milestone review, or a real blocker.
