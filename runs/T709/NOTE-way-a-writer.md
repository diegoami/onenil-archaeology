# Note for F701's addition (way A: who leaves the word), 2026-12-25; to move to `task/T709-way-a-writer` once T709 is on main

- [confirmed: `writers-m93-e0287-r0001.json`] At m93's entry 287 the slot was last written by `enter 2,0` of `24BC:0259`, pushing the BP of `24BC:098F` (`3E70h`). Chain: `098F` <- `24BC:0C58` <- `1998:00D6` <- `0AB9:79ED` <- `0AB9:7A02` (at `7B4B`) <- ... <- `01EF:4D66`. `098F` polls the mouse; `0259` tests a button bit. Its `enter` lies 34 bytes below `098F`'s BP.
- [confirmed: listing `7A02`-`7B76`] Each pass of the loop over 1..22 ends in `call 79ED` (`7B4B`), after the `72BB` call (`7B38`) under which `5D4D` lies.
- [confirmed: listing `24BC:092B`, `093B`-`094C`] Byte `+7` of the record at `DS:F918` is set to 1 when INT 33h function 0 answers `FFFFh`: a mouse driver is there. `098F` returns at once when it is 0 (`0996`).
- [confirmed: listing `1998:00D6`; F634] Byte `+2` of `[DS:D7D2]` is the watched match's speed (0 to 30, Left and Right): the delay after each record. At 0 `00D6` returns at once, without a poll.
- [derived] So the word is the BP of the mouse poll with a mouse driver and a speed above 0.
- Open: whether anything between `7B53` and `5D4D` can reach the same depth on another path (none did before entry 287).
- To add with F701's addition, a dated pointer line in F634: "[derived] (F701) Left and Right do not change only speed or screen: at delay 0 the mouse poll does not run, so way A into `2BDF` reads another word. Not run at delay 0."
