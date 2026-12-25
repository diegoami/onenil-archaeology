# T691 values

## Week 1

| | a | b | c |
| --- | --- | --- | --- |
| R: poll | 3000 | 3000 | 42000 |
| R: draw | 4732 | 4732 | 77721 |
| at the poll | `D0B8`=1, `D074`=0, `D075`=0, `D1CC`=0 | `D0B8`=1, `D074`=0, `D075`=0, `D1CC`=0 | `D0B8`=0, `D074`=0, `D075`=0, `D1CC`=0 |
| after that step | `D0B8`=1, `D074`=1, `D075`=1, `D1CC`=0 | `D0B8`=1, `D074`=1, `D075`=1, `D1CC`=0 | `D0B8`=0, `D074`=0, `D075`=0, `D1CC`=1 |
| minutes left | 88 | 88 | 43 |
| `D0C4`, `D0C5` at R | 0, 0 | 0, 0 | 2, 1 |
| draws of the week | 27147 | 27147 | 97731 |
| draw sequence sha256 | `4e5b9a0dfb812d45312ed6d921597903783b04ba99028adfc2174b4a5ea8467d` | `4e5b9a0dfb812d45312ed6d921597903783b04ba99028adfc2174b4a5ea8467d` | `8d52201d10b285b30e3fc9b016dfe4382eab8d11d0a209727d4a61025868673d` |
| image sha256 | `1f23fa5cbbecf6adffb74ff0a5d1260f4feaf995b7d353854b1cd0674187aaa6` | `1f23fa5cbbecf6adffb74ff0a5d1260f4feaf995b7d353854b1cd0674187aaa6` | `216fb576e59fdddc4f99894d9460e98259a5c3e64ccec991c1b7b17b08282398` |
| result byte (for, against) | 34 (2, 2) | 34 (2, 2) | 49 (1, 3) |
| `D0C4`, `D0C5` at the end | 2, 2 | 2, 2 | 3, 1 |
| polls | 3089 | 3089 | 42800 |
| entries never reached | none | 1 | none |

## Week 1 of a and b: after R

137 ticks, none after the press. The statistics are drawn at draws 4732 (the press), 5706, 6137, 7199, 7253, 9075 and 10020.

## Week 2 (no key)

| | a and b |
| --- | --- |
| draws | 180882 |
| draw sequence sha256 | `9182e719b0058ce926ac930e71e4769af4b0bb907fd348e3bab4795b16e1ef3b` |
| image sha256 | `1747d0baf0ecd27167bdde4bc7e8e1d3d536380e5101ce3fac5f05d8f23cdb65` |
| result byte (for, against) | 17 (1, 1) |
| at the first tick (draw 258) | `D0B8`, `D074`, `D075`, `D1CC` all 0, minutes left 91 |
| ticks | 3751 |
| statistics drawn at draws (minutes left) | 82809 (45), 163765 (0) |

## Run c: R held, then acted

The statistics are drawn at draws 73615 (45 minutes left, half time), 77969 (43: the held R acts), 78758 (30) and 80547 (0). 1944 ticks.

## Week 2 of run c (no key)

| | c |
| --- | --- |
| draws | 182563 |
| draw sequence sha256 | `04f6af93fd64c38867c7c522a76e1c9d8776373126d9bce392bc56a782fc0f2e` |
| image sha256 | `bd90b41fbc3989c71c11a447348f1532d4b2a98cf7791b794bdf356873fea5b4` |
| result byte (for, against) | 48 (0, 3) |
| at the first tick (draw 258) | `D0B8`, `D074`, `D075`, `D1CC` all 0, minutes left 91 |
| ticks | 3930 |
| statistics drawn at draws (minutes left) | 81929 (45), 165443 (0) |
