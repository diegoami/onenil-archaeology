# T698 values (sealed: F693 holds rules, start and keys only)

All four forks of one first half: 79,811 draws at the half-time team screen (45 minutes left), image there sha256 `360b62c4f0710bc9d510c7897d2ff1aec53f986850625f1079a2f3ac961704da`.

| Run | Week's draws | End image sha256 | Result |
| --- | --- | --- | --- |
| A (`s`, `n`) | 173,440 | `89e58d892282f9660e6522135db12fa064cc417c10ea6005ca47e9b4fc517620` | 3-0 |
| B (`s`, `y`) | 173,440 | `e645923373a728a6287b4c4b59b9eb9410c30bad47cb3c78fdb1f5a026913cc2` | 3-0 |

The same result board in both (digest `5213eab2…`).

**Saved bytes that differ between A and B at the week's end: one.** `[DS:D7BE]` offset 38,728: byte +0Dh of the 15-byte record of player 2581 (the squad page's first row), 0 in A, 2 in B: listed for transfer. At the screen itself A changes no saved byte and B that one.

**Keys at the screen** (the cursor byte `DS:037E` is 1 throughout):

| Key | A | B |
| --- | --- | --- |
| `space` | the squad page opens | the same |
| `s` | the question `Sell <name>? (Y/N)` comes | the same |
| `n` / `y` | the squad page, unchanged | the message that the player is placed on the transfer market |
| (`space`) | - | the squad page again |
| `Escape` | the team screen | the same |
| `Return` | the match goes on | the same |

**`F` at this screen:** on the squad page nothing happens (the same screen, no question, no byte). In the player panel (`space`, `space`) the screen changes after `f` but no question comes and no byte changes.
