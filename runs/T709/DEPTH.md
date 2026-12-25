# T709: the stack's depth when the match loop runs (a note for F701)

[designed] A note from a second session; F701 (T279) takes it. Records: `depth-week-{10,14,20,22,34}-r0001.json`, `depth.py`, `check_depth.py --check`.

## The rule

[confirmed: the listing, `seg_0AB9_13.asm`, `seg_0AB9_21.asm`] The match loop `0AB9:7C3F` has four callers and no other way in. All four are near-called by `0AB9:E008` at the same stack depth (the arguments pushed between them are popped by their callees), so their `BP` is the same and the stack pointer at `7C3F` differs only by the caller's locals:

| entry | call | chain | caller | its locals | `SP` against the first half |
| --- | --- | --- | --- | --- | --- |
| first half | `7DC8` | `7DCB` / `E05E` | `7D86` (`enter 4`) | 4 | 0 |
| second half | `7E6E` | `7E71` / `E064` | `7DD3` (`enter 0Ah`) | 10 | **-6** |
| extra time, first half | `7EB9` | `7EBC` / `E0B6` | `7E73` (`push bp`) | 0 | **+4** |
| extra time, second half | `7EEB` | `7EEE` / `E0B9` | `7EBE` (`push bp`) | 0 | **+4** |

So the offset is **4 - L**, `L` the locals of the routine that calls the loop; every frame inside the loop moves by it.

## What does not move it

[confirmed: the listing]
- A team screen, a change of view, a goal's or an injury's screen are inside the loop: no new entry.
- The shoot-out (`7EF0`) does not call `7C3F`.
- Another watched match, or a second one in a week, comes by the same chain: `E008` is called only at `E432`, `0AB9:E1F2` only at `EBDF` (in `EAB6`).
- The way into the week: the main menu `0006:1B52` is called only at `0000:0048`, the week `01EF:4D08` only at `0006:1D17`, `EAB6` only at `01EF:4D61`. No recursion: a loaded game and a new one reach the loop at one depth.

## Measured

[confirmed: the records, `check_depth.py`] `SS` = `403F`, `SP` at the first half's entry `3EA2`. Five week images (T705's 10, 14, 20, 34, T701's 22), Watch off, **extra time forced** (declared: `DS:0D2A` := 1, `0AB9:D904` answered 1 and then 0): 0, -6, +4, +4 in all five. `0AB9:1AE2` from one chain (`DC71` < `DFEC` < `7C71` < the loop) is entered at `3E4E`, `3E48`, `3E52`, `3E52`.

[source: T267's record `runs/T709/newgame-m93-r0001.json`, a watched week] 11 chains of `1AE2` are seen in both halves, each exactly 6 lower in the second.

## Limits

- Watched extra time was not run; the offsets there rest on the listing and on the unwatched runs.
- The way into the week is read, not run: the harness starts from one state at the main menu.
- The offsets are of the loop's entry. Which routine's word lies in a given slot depends on the calls made before, and is F701's matter.
