# Handover for a local session (2026-12-16)

For a session on the owner's own machine, with the private cache and an emulator. The durable background is [docs/handover.md](handover.md) and the `CLAUDE.md` of each repository (rules 10-21 in force). This page says what the cloud sessions did, what only a local session can do, and the pitfalls they met.

## Where things stand

- **onenil-archaeology `main`** is at `3a3580ee`, the merge of PR #597 (T266). No PR of the cloud sessions is open apart from the one that carries this page (#599). Issue #598 is the owner's ("Ghidra 12.2: retain DOS workarounds; investigation and planned upgrade"), opened while these sessions ran; the cloud sessions did not read it.
- **Next numbers:** the next issue or PR number after #599 is **#600** (one counter); the next finding is **F262**, the next task **T267**.
- **onenil** (the Rust rebuild) was not touched in these sessions.
- The cloud sessions worked on the branch `claude/gallant-keller-xema8r`; a local session starts its own branch from `main` (rule 2: one task at a time per checkout, never `git stash`, never force-push, never rewrite `main`).

## What the cloud sessions did, T255 to T266

All of it is static: no `.cache`, no emulator, so **no run of the original** is behind any of it, and every PR says so. Each task reads routines from the committed listings and runs them as machine code (Unicorn, from the listing's own bytes, no executable needed) against a Python model, with a model probe (`tools/model_probe.py`, zero survivors), an immutable record and wrong-reading tests.

| Tasks | Findings | What |
| --- | --- | --- |
| T255 | F250 | the autosave/viewer 12-byte difference is the Players screen's reorder and recount |
| T256 to T260 | F251 to F255 | the path splitter, the fixture list's Return key, the Insert key, the squad browser and squad screen, the job application |
| T261 to T264 | F256 to F259 | the cup results screens end to end (the control, the first and second pages, the group tables page) |
| T265, T266 | F260, F261 | the first two tasks of the **match engines' reading**: small geometry and side predicates (`0AB9:1C7E` to `2304`), the entity-record and pitch-map helpers (`1998:081B` to `0E25`) |

- Milestone **#591** (T255 to T264) is open with its review prompt. T265 and T266 are in no milestone yet. Milestones #550 to #553 (T180 to T251) are still unreviewed. The owner runs the reviews; a session writes the prompt and never starts one (rule 4).
- `docs/uncited-audit.md` shows what is left to read: of the 332 routines the week graph lists as uncited, at least 128 in the match engines are named by no finding (about 9,000 instructions, mostly one connected cluster in segment `0AB9`). The next static tasks climb that cluster's call graph.

## What only a local session can do

Open points that need a run of the original:

1. The stored screens' cells (`DS:4EAE`, `4EF4`, `59A6`). F258 notes that `59A6`, the draw-due screen, was never witnessed.
2. The DOS layer's retry paths for error codes other than 2 and 5, and the drive question's screen (never seen).
3. What the two game-record tables are (the byte `+0x18 + i` that `01D0` compares with the club and clears, and the 3-byte entries at `+0x18 + 3 m`), and what a player's byte `+6` is (F255 reads it as a signed byte, halved at a new job).
4. Whether a key word can have a non-zero high byte.
5. Checking the static models against real runs where they were only checked against machine code: F259's group tables with fewer than four clubs and with flag 0, F251's two quirks (`X:name` reads a stale stack byte, `::A\\\` hangs `16B0`), F252 to F255, and the thresholds and tile values of F260 and F261 (what they mean on the pitch is not read).
6. The two tests that depend on the private cache and fail in a container whose cache differs (`tests/static/test_player_panel.py::test_the_supplied_save_gives_the_records_and_the_survey_of_the_record` and `tests/static/test_player_skills_view.py::test_the_survey_of_the_saves_is_the_record`; they expect a survey of 134, one container saw 136).

## First commands

```bash
python3 tools/artifacts.py pull
```

Rule 17: never track `.cache` (and name every path in `git add`, never `git add -A`). Rule 18: take the capture lock, `flock .cache/capture.lock`, before any emulator capture. Rule 14: no original byte in git; records hold digests, counts and decoded values (`tools/check_originals.py`).

## Pitfalls the cloud sessions met

- **The full static suite:** one pytest process over `tests/static` is killed for memory (about 14 GB, at 77 %, in a test that passes alone). Use `tools/run_static_tests.sh`, chunks of 20 files, one summary line each (5,662 passed, 76 skipped at T266).
- **The model probe:** `python3 tools/model_probe.py runs/T<nn>/check.py comparison_problems` must end with 0 survivors; run it alone; wait on its PID, never with `pgrep -f` (it matches the waiting shell). Equivalent mutants are removed by restating the model (a redundant test, a default, a wrap that cannot happen), not by weakening a test; thresholds the random calls rarely reach need a deterministic boundary grid.
- **The week graph:** a finding that names a routine as `segment:address` changes `static/1-0-exe/week-graph.tsv` and `week.md`. Rerun `python3 tools/static/weekgraph.py` and commit both, or CI fails at the index step.
- **CI** takes 35 to 60 minutes; do not poll in a loop. Merge with a merge commit pinned to the 40-character head sha: `gh api -X PUT repos/diegoami/onenil-archaeology/pulls/<n>/merge -f merge_method=merge -f sha=<sha>`.
- **Check before opening a task:** grep `findings/` for the routine's address and for the ranges in `[confirmed: seg_... A-B]` source lists. T262 to T264 each listed something as unread that earlier findings had already read.
- **The harness:** the memory regions an oracle uses must lie above the data segment (it ends at linear `0x38640`), or they overwrite the game's variables; the far pointer is pushed after the word arguments; a byte result leaves a stale high byte in AX (compare the low byte); `DS:CF47` is the high byte of the word `CF46`.
- **Approvals:** the cloud sessions asked once per task before opening a PR; the owner answered "Open and merge". There is no standing permission.

## Decisions that are the owner's

- When to run the milestone reviews (#550 to #553, #591).
- The three departures of rule 18, only after the faithful game: more substitutions, the centre forward fix, players on international duty tired and not absent.
- Iteration 2's data source, once iteration 1 is complete.
