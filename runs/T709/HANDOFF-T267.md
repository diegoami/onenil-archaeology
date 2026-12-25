# T709, the three watched weeks of new games m06, m93, m176: hand-off (2026-12-25, about 07:35 UTC)

Branch `task/T709-weeks-T267`. No pull request. Addresses, numbers and digests only; images are on the Drive.

## Done

- Week 1 of each, loaded in a new session, Watch on, `first-eligible-remaining-v2`, nothing forced: `runs/T709/newgame-{m06,m93,m176}-r0001.json` (programs `week_chain.py`, `parent_any.py`). Per entry of `1AE2` through `1B34`: return, word, slot, chain of callers, SS, SP at BP, segments, and the candidates `r_of_1BD6`, `last_1F33_push`, `previous_call`.
- Reported to the main session, which says onenil (values stored before the runs) is equal for m06 and differs in m93 and m176 only through the entry into `2BDF` by `5D4D`. Not checked here.
- m06 entry 3257 is the one recorded `2BDF` entry by the other way (`2CA2` from `3DBD`); its word is not the slot plus 34.

## Running: who wrote the slot last (`writers.py`)

One process per image, started about 07:33 UTC, no snapshots: **a replay that dies starts again from the week's start** (the same command). Each writes `runs/T709/writers-mNN-eNNNN-r0001.json` as its entry is reached (draw order), after asserting that draw, word, slot and chain equal the week record; commit each. `--` entries count from 1 in the week record.

| Image | Entries (draw) |
| --- | --- |
| m93 | 287 (15,349, `2BDF`), 758 (40,550, `27CE`), 3004 (149,746, `27CE`) |
| m176 | 380 (25,057, `2BDF`), 1817 (146,313, `2F4C`), 1921 (149,681, `2F4C`), 2587 (183,005, `2BDF`) |
| m06 | 210, 877, 2554 (`27CE`), 3257 (132,150, `2BDF`), 3395, 4203 (`27CE`), 4353 (166,792, `2BDF`) |

Without the hooks a week ran at about 18 draws a second; with them it is slower (not measured), so the late entries are hours away.

```
C=.cache/oracle/T709; export PYTHONDONTWRITEBYTECODE=1      # hold .cache/capture.lock (flock) around all of it
python3 runs/T709/writers.py m93  21d827b741a93d224626c602f8b081f0bdbf6541d26b84691cd9b513a3d02e69 287 758 3004
python3 runs/T709/writers.py m176 03d0b5c76075aecfb84f3f925289aa5b44d9cbc6723b26cd69399fd2561bd016 380 1817 1921 2587
python3 runs/T709/writers.py m06  28d77eea3c81b263cd2d711f5be3aed9e78c6a886a8436321af3021a8782394e 210 877 2554 3257 3395 4203 4353
```

It refuses to start if `$C/writers-mNN-<first entry>.pkl.gz` exists (none is written).

## Inputs

Drive `onenildrive:oracle/T709/` (remote of `docs/artifacts.md`); put the three under `.cache/oracle/T709/img/`.

| File | sha256 |
| --- | --- |
| `newgame-m06.1-0` | `28d77eea3c81b263cd2d711f5be3aed9e78c6a886a8436321af3021a8782394e` |
| `newgame-m93.1-0` | `21d827b741a93d224626c602f8b081f0bdbf6541d26b84691cd9b513a3d02e69` |
| `newgame-m176.1-0` | `03d0b5c76075aecfb84f3f925289aa5b44d9cbc6723b26cd69399fd2561bd016` |
| `week1-end-newgame-m06.1-0` (after the week) | `bc17363918679d34e6434e8d0f922d3eb2068c495e067f247577e99429fc8f7e` |
| `week1-end-newgame-m93.1-0` | `c9e1ad47174de6b1c61105a9fca424031d484b8e16d41c6aa9f966b1d1d50982` |
| `week1-end-newgame-m176.1-0` | `e795475ffc7f3ddf2dd4bddde3c0da28cc99934fa150d7a3be9b6087e86f657b` |

No snapshot is worth keeping: the weeks' were removed when they ended.

## Still unknown

- **Who writes the word** read at each listed entry, through which callers (the replays).
- Whether that writer runs on every way to `5D4D` (by listing, once the writer is known). `2BC6` is called from `2CA2` (in `2C84`, from `3DBD` in `3D66`) and from `5D4D` (in `5D1F`, from `5DB4` in `5DA3`, from `734C`).
- For the way by `3DBD`: `3D66` calls `1F0C` (`3D74`), `35F8` (`3D8C`) and `0AB9:0000` (`3D9D`) before it; the slot lies 46 bytes below `3D66`'s BP by a count from the listing, not run.

## Added 08:08 UTC

- m93 entry 287's writer is answered (`NOTE-way-a-writer.md`, `writers-m93-e0287-r0001.json`). Once a second `2BDF` entry names it (m176 380 is nearest), all replays may stop.
- The note holds the text for `task/T709-way-a-writer` (from main, after T709's pull request merges), with a pointer line in F634.
- Open check: way A at watched-match delay 0 (no run made).
