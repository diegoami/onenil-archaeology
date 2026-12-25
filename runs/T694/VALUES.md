# T694 values (sealed: not in findings/F689.md until onenil has given its own)

Draws from the week's start. Squad words are the club's twenty, by place.

## Forced substitution, a reserve keeper on the bench (declared at draw 83,000)

| Variant | What happens | Ends | Image |
| --- | --- | --- | --- |
| no key | notice at draw 90,202 (minute 49); team screen; PLAY GAME refused for ever | stopped after 600 key waits at 90,202 | `a05d4742` |
| Escape at the notice | the same | the same | `a05d4742` |
| change keeper (place 11 after the re-sort) for place 14 | accepted; D6E2 1 to 0 | run 4,000 draws on, to 94,202 | `cc6f9c6c` |

D6E0, D6E1 are 1, 1 at the notice and after the change. Squad after the change: 2598, 2583, 2592, 2582, 2584 ... 2593, 2581. Draws first differ from T661 at 83,021.

## No reserve keeper (declared at draw 83,000)

No key and Escape at the notice: the same as with a reserve keeper (notice at 90,202, `has no goalkeeper : hit any key` at every PLAY GAME, 600 key waits), image `58cd3333`.

## R in the first half of extra time (from T660's `7E73`)

R at draw 168,450 (minute 59, 1-1). The rest is unwatched: 2-1 at 169,207, 2-2 at 169,567. `7EBE` at 169,748 with its team screen; `8434` at 171,292; the order screen comes and takes T660's twelve keys. `D074` reads 1 at `8434` and 0 at `7EF0`: the shoot-out is watched again. End: 187,654 draws, image `4074a863`, result 2-2, `D0C4`, `D0C5` = 7, 6, `D074`, `D075`, `D1CC` = 1, 1, 0. Draws first differ at 168,450.

## No reserve keeper, the change fork

The keeper (by then at place 11) for place 13, id 2593 (the first fit player of places 12-14; 2591 at place 12 cannot play): the swap is accepted (`D6E2` 1 to 0, `D6E1` 1 to 0), and the squad reads 2582, 2583, 2592, ... 2590, 2593, 2591, 2581: 2593 at place 11, the keeper at place 13, an outfield player at place 1. PLAY GAME is still refused with `has no goalkeeper : hit any key`, 600 key waits; stopped at 90,202, image `7d5a376d`. Not tried: `H` (hire youth player) on the squad screen.

## The position keys at the notice's squad page (case with no reserve keeper; key by key from a snapshot at 90,202)

| Keys after Space (message), Space (squad) | Result |
| --- | --- |
| `h` | `Cannot hire youths after match has started : hit any key` |
| Down ×9, `r` / `r r` / `r r r` | place 10 (2590, position 12): 13 / 0 / 1 |
| `R` / `R R R` on place 1 (2582, position 2) | 1 / 13 (through 0) |
| Down ×9, `r r R` | 13 |
| Down ×12, `r` (bench, place 13) | 12 to 13 |
| Down ×11, `r` (bench, cannot play, 2591) | 13 to 0 |
| Down ×10, `r` (the keeper) | `Goalkeepers cannot be repositioned : hit any key` |
| Down ×9, `r r`, Escape, Return | PLAY GAME accepted; 2590 (position 0) sorts to place 1; the match runs |
| `R R`, Escape, Return | PLAY GAME accepted; 2582 (position 0) at place 1; the match runs |

## R in the second half of extra time (from T660's `7EBE`)

R at draw 196,120 (minute 75, 1-1). The rest is unwatched with no goal; `8434` at 197,513 with `D074` 1, `7EF0` with `D074` 0; the order screen takes T660's twelve keys; the shoot-out is watched. End: 213,616 draws, image `fd1c80c464d46a704a05bf0531466a5c1f4e8d518ad77205d7cf4b8c634eeb3a`, result 1-1, `D0C4`, `D0C5` = 9, 8, `D074`, `D075`, `D1CC` = 1, 1, 0. Draws first differ at 196,120.

## The week's end after `r r` (no reserve keeper)

PLAY GAME accepted at draw 90,896. Eleven then: 2590 (position 0, place 1), 2583, 2592, 2582, 2584, 2585, 2586, 2587, 2588, 2589, 2581 (the unfit keeper, place 11). 172,268 draws, image `7ec3cf82cc8e2bc2b41fe47fe12c21f1c98facaad757e0c6a5258579ecbe1957`, result 2-1, `D0C4`, `D0C5` = 1, 2, week 7 to 8. In the end image player 2590's `p8+6` is **0** (12 at the start; first position `p8+7` still 12).

## The week's end with a reserve keeper

The change (place 11 for place 14, id 2598) at draw 90,202; the loop's keys and T661's two later entries (`Down`, `Up`) after. 189,826 draws, image `eb01d9e306801b42f90084afab19a851f88edcd088662cb67b3ae9eefe312f44`, result 2-0, `D0C4`, `D0C5` = 0, 2, week 7 to 8. No further screen waited for the human about the keeper.
