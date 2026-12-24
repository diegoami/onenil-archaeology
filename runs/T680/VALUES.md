# T680 (F675): the values

Sealed from the finding (`docs/process.md` section 6). Records: `view-r0001.json`, `forks-r0001.json`, `list-r0001.json`.

## View 2, the whole match

| | View 0 (T676) | View 2 |
| --- | --- | --- |
| Draws of the week | 176,134 | 176,134 |
| First differing draw (chain, range, value) | | none |
| Goals | 1-4 | 1-4 |
| The view byte at the start and the end | 0 | 2 and 2, no write |

Result, player rows, goal lists, key waits, actions, week and team selections are equal. The saved images (194,426 bytes) differ only at byte 146,374 (0 and 2). One of the 11 captured screens differs (the seventh).

## Mark and the list's keys, from tick 61 to the end of the match

| Fork | Draws after the fork | First differing draw | Byte `p15[11]` of the player in place 2 at the end | Word `+0x14` of the on-pitch records |
| --- | --- | --- | --- | --- |
| `none` | 164,012 | none | 0 | none |
| `looked` | 164,012 | none | 0 | none |
| `mark-once` | 164,012 | none | 64 | none |
| `mark-twice` | 165,776 | 12,107 | 64 | record 2: 2,203 |
| `c-place5` | 164,012 | none | 0 | none |
| `r-place5` | 171,187 | 14 | 0 | none |
| `r-c-place5` | 164,012 | none | 0 | none |

`draws` counts from the fork, 1,447 draws into the week. A fork with no differing draw has the same count, callers and ranges as `none` to its end.

The player in place 5 (2594): age byte 30, role 5, club position 5 at the fork. `list-r0001.json`, the list before the keys and at the next tick (place: [player, role, club position]):

| Script | Changed |
| --- | --- |
| `c-place5` | nothing |
| `r-place5` | place 5: [2594, 5, 5] to [2586, 5, 5]; place 6: [2586, 5, 5] to [2594, 6, 5] |
| `r-c-place5` | nothing |
