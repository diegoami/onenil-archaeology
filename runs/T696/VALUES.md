# T696 / F691 values

Youth: player 3700; menu image `95eca02f353d0968f8ba45ac713e2ce7c96ee9edba372285978185756f793c2e`.

| | in the session | after the reload |
| --- | --- | --- |
| youth's byte | 16 | 9 |
| `1043`, domestic only | 0 | 1 |
| `1043`, foreign only | 1 | 0 |
| `2BA1`: buyer clubs accepted | none | 128, 140, 152, 157, 159, 161, 164, 171 |
| `2BA1`: calls with a second draw, of 176 | 9 | 1 |

Seed word at both: `58C5h` (bytes `c558` in memory order, as the record has them); it is put back after each call, so every call draws from the same word. The youth's club is 30 (country 16); the league's country is 9.
