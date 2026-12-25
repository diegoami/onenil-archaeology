# T709, the depth: where it stands (for whoever carries on)

The table and the rule are in [DEPTH.md](DEPTH.md). Nothing is running.

## Measured

`depth-week-{10,14,20,22,34}-r0001.json`, checked by `python3 runs/T709/check_depth.py --check` (no originals needed): first half, second half and both halves of extra time at 0, -6, +4, +4 (`SP` 3EA2 at the first). Watch off, **extra time forced**. Watched: week 14 up to the first half's entry only; T267's `newgame-m93` record (branch `task/T709-weeks-T267`) agrees for the first and second half.

## Read from the listing only

The four callers being the only way in; team screen, view change, notices and a second or another watched match not moving the depth; the way into the week not moving it. None of these was run.

## Measuring further

    python3 runs/T709/depth.py week-14 --extra          # Watch off, extra time forced, about 1-3 minutes
    python3 runs/T709/depth.py week-14 --watched        # stops at the first entry
    python3 runs/T709/depth.py week-14 --seeds 1 2 3    # other match courses

Each run writes the next free `depth-NAME-rNNNN.json`. A watched run through all halves needs the script changed not to stop at the first entry, and takes hours.
It runs under Unicorn and needs the private cache (`python3 tools/artifacts.py pull`, the start state T04) and these images from the Drive (made by onenil, not by the original):

| name | Drive path | put at | sha256 |
| --- | --- | --- | --- |
| `week-10` | `oracle/T705/week-10.1-0` | `.cache/oracle/T705/week-10.1-0` | `5eda439f2f2f447466cf7e9924ee565d647e63df366bb63dc0b23c7fb7d576f0` |
| `week-14` | `oracle/T705/week-14.1-0` | `.cache/oracle/T705/week-14.1-0` | `3a0cfe25b516f2cb06b98daa0fba31b9aae19ea1ff5e7d003eeb051709b90c53` |
| `week-20` | `oracle/T705/week-20.1-0` | `.cache/oracle/T705/week-20.1-0` | `965d5c782db946e9453ecb3b84f6f76f2e4b235996388a9d6fafc42143ad1d8d` |
| `week-22` | `oracle/T699/career-r0004-week-21.1-0` | `.cache/oracle/T701/week-21.1-0` | `392ed82fc4d5626799a64dbca3431743f6bdea7579c827d07f3ac7754cc4e6d4` |
| `week-34` | `oracle/T705/week-34.1-0` | `.cache/oracle/T705/week-34.1-0` | `1763d64c5bea5e55ef8697043a1f668bf7043b66086a92a647c5932b81422725` |
