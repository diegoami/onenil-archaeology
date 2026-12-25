# T705 / F698: adding week 31, the last week

State: `findings/F698.md` holds ten of the eleven sampled weeks and passes its checks. Week 31 was still running in another session (branch `task/T705-weeks-T279`) when this was written, 2026-12-25.

## Where the inputs lie

- **Record**: `runs/T705/week-31-r0001.json` on `task/T705-weeks-T279`, pushed when the run ends.
- **Start image**: Drive `onenildrive:oracle/T705/week-31.1-0`, sha256 `b30acb0137639b97f6e78f49bead8f25b1f3971aa1030447541e0479c1add041` (in `images.json`).
- **End image**: Drive `onenildrive:oracle/T705/out-week-31.1-0`, uploaded after the run; its sha256 is the record's `image_sha256`.
- **The other weeks**, for anyone re-running `decode.py`: start images `oracle/T705/week-NN.1-0`, end images `oracle/T705/out-week-NN.1-0`. Weeks 40 and 57 (end images `out-week-40.1-0` `f156d00c…` and `out-week-57.1-0` `bb2a2064…`, with their `-draws.json.gz`) were copied there on 2026-12-25 and read back by digest.
- **If the run is lost** (no record on that branch): play it again, `python3 runs/T705/parent.py 31`, with the start image in `.cache/oracle/T705/` (the originals are needed; 4 to 7 hours; snapshots every 15 minutes, a restart goes on). Copy `.cache/oracle/T705/out-week-31.json` to `runs/T705/week-31-r0001.json`.

## Steps, on `task/T705-watched-sample`

1. `git fetch origin task/T705-weeks-T279 && git show origin/task/T705-weeks-T279:runs/T705/week-31-r0001.json > runs/T705/week-31-r0001.json` (do not merge the branch).
2. `rclone copyto onenildrive:oracle/T705/week-31.1-0 .cache/oracle/T705/week-31.1-0`, and the same for `out-week-31.1-0`.
3. `python3 runs/T705/decode.py runs/T705/decoded-r0002.json 31` (it checks both images against the record).
4. `python3 runs/T705/check.py --table`: put week 31's line into the table of `findings/F698.md`, between weeks 27 and 34, unchanged.
5. In `findings/F698.md` also: add `decoded-r0002.json` to **Records**; drop the first bullet of **Limits** ("Week 31 is not in yet"); in **What onenil has**, replace "ten of the eleven weeks were then equal, week 31 still running" by what the comparison of week 31 gave (ask who holds onenil; do not assume it is equal). In the week 14 bullet, "against 10 to 16 elsewhere" must still be true of week 31's screens count.
6. The start image says week 31 is a League Cup tie (kind 3) at a neutral ground against club 107, to be decided that day. If it ended level (status nibble 8 on either entry), say so in a bullet; the shoot-out can be read from `out-week-31-draws.json.gz` as `shootout-week-14-r0001.json` was (a draw with `0AB9:8408` among its callers).
7. No test change: `tests/static/test_t705.py` runs `check.py`, which takes the new week by itself.
8. `python3 runs/T705/check.py --check && python3 runs/T705/check.py --mutation`, `python3 -m pytest -q tests/static/test_t705.py tests/static/test_index.py tests/static/test_ci_chunks.py tests/test_check_originals.py`, `python3 tools/check_originals.py`.
9. Merge current `main` (the task index and `ci.yml` lines may conflict: keep both sides), commit with each path named, push.

This file may be deleted with the commit that adds week 31.
