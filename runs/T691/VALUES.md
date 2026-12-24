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
