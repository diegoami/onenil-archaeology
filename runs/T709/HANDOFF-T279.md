# T709 (and T705 week 31): hand-off, 2026-12-25

## Done

- `findings/F701.md`: the callers' table, the harness's values, the open points (unfinished, no checker).
- `run.py` and the two stopped recordings on the shipped save; `week.py`, `parent.py`, `week_any.py`.
- T267's weeks m06, m93, m176: `task/T709-weeks-T267` at `381f89e9` (not merged into this branch).
- T705: weeks landed so far are on their branches; this session's week 54 is `runs/T705/week-54-r0001.json` on `task/T705-weeks-T279`, end image `oracle/T705/out-week-54.1-0` on the Drive.

## Running when written (this cloud session's container)

**Since: m01 and m02 have ended** (08:00 UTC); their records are on this branch, their end images `oracle/T709/week1-end-newgame-m01.1-0` and `-m02.1-0`. Only T705 week 31 runs; the T709 rows below are no longer needed.

| Run | Branch and head of the code | Start image (Drive, sha256) | Snapshot (Drive, sha256; state as of about 07:16 UTC) |
| --- | --- | --- | --- |
| T705 week 31 | `task/T705-weeks-T279` `66d8bc91f56d555147e1a7c02a901e39825e2907` | `oracle/T705/week-31.1-0` `b30acb0137639b97f6e78f49bead8f25b1f3971aa1030447541e0479c1add041` | `oracle/T705/out-week-31.pkl.gz` `6f330f6dc4af73fdd8de945189ef7ccd55767e0fe90c43625faf2eea27c0e2c5` |
| T709 m01 | `task/T709-unwritten-word` (this branch) | `oracle/T709/img/newgame-m01.1-0` `09e25c46c432345e3d3a11d910fdb8f9c2c49999019a822de6b2aa23dba66f1f` | `oracle/T709/week-m01.pkl.gz` `44ffa2df9de05d60e21217480d5f72b460d5d770b0459eea5305a1b6ebaaccca` |
| T709 m02 | the same | `oracle/T709/img/newgame-m02.1-0` `4ffbbadb0a05de1ad0d6c8c461734f2248393cc0503911e4fa047195b8546bfc` | `oracle/T709/week-m02.pkl.gz` `016e399bd30dbcf9fc95190c45df18314cf1b512b70d1980c91dc2c90f9e4ecf` |

Older snapshots of m01 and m02, one each 15 minutes up to about 07:16 UTC, are in `oracle/T709/keep/` (for the writers of rare entries without a run from the start).

While the container lives the session finishes these runs and pushes each record to the branch above. If a record `runs/T705/week-31-r0001.json` or `runs/T709/newgame-m0N-r0001.json` is missing, resume it.

## Resume elsewhere

Needs: the original files (`python3 tools/artifacts.py pull`), Unicorn **2.1.4** (the snapshot refuses another version, or changed harness code: check out the head above), Python 3.13 (what wrote the pickles). Resuming on another machine has **not** been tried.

T705 week 31, from a checkout of `task/T705-weeks-T279`:

```
mkdir -p .cache/oracle/T705
rclone copy onenildrive:oracle/T705 .cache/oracle/T705 --include 'week-31.1-0' --include 'out-week-31.pkl.gz'
python3 -B runs/T705/run.py 31        # takes .cache/capture.lock; goes on from the snapshot
```

It writes `.cache/oracle/T705/out-week-31.json` (and `.1-0`, `-draws.json.gz`). The record is that JSON as `runs/T705/week-31-r0001.json`, **after replacing any `team_selections[].refusal` text by its length, sha256 and kind** (the line names a club); upload the `.1-0` to `oracle/T705/`.

T709, from a checkout of `task/T709-unwritten-word`:

```
mkdir -p .cache/oracle/T709/img
rclone copy onenildrive:oracle/T709/img .cache/oracle/T709/img
rclone copy onenildrive:oracle/T709 .cache/oracle/T709 --include 'week-m0?.pkl.gz' --max-depth 1
python3 -B runs/T709/parent.py        # both weeks, takes the lock when free; or week.py m01 under flock
```

Each writes `runs/T709/newgame-m0N-r0001.json` itself (addresses, numbers, digests); upload `.cache/oracle/T709/newgame-m0N.1-0`.

## What F701 still lacks

See its "Open" section. In short: the per-byte writers and chains of `27CE`, `2BDF` way 2 and `2F4C`; T268's note on the depths of the ways into `7C3F`; `82DA` and `8302`; checker, test, task file, index and CI lines.
