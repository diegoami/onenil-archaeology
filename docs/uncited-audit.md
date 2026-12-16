# Audit of the week graph's uncited routines (2026-12-16)

`static/1-0-exe/week-graph.tsv` calls a routine *cited* when its `segment:address` appears in a finding or static doc (`tools/static/weekgraph.py`). On 2026-12-16 (after T264, `main` at the merge of #592) it lists 332 of 671 game routines as uncited. This audit asks how many of them are nevertheless covered. [derived: the script below, run over `findings/*.md`, `static/1-0-exe/*.md` and `docs/*.md` except `week.md` and `handover.md`]

| Class | Routines | What it means |
| --- | --- | --- |
| covered by a range | 84 | a finding's `[confirmed: seg_SSSS_NN.asm A-B, ...]` source list holds the routine's address in a range (24 season, 20 unknown, 12 match, 10 finance, and the rest): read, but not by its address |
| bare address only | 83 | the four-digit address appears in a finding (69 in the match area): a mixed class (twelve sampled while writing this audit): some are reads (`63E3`, `6589` in F19), some range endpoints or a "not read" (`19CD` in F196), some other numbers (a step id) |
| not mentioned | 165 | no finding or doc names the address: the open backlog (**141 in the match engines**, 24 elsewhere) |

So the 332 overstates the gap by the 84 routines read through a range. **At least 165 routines are untouched by any finding**, 141 of them in the match engines (the watched engine the first playable needs), and 24 in the other areas. The bare-address class needs a read of each mention to settle; the sample of twelve gave about half reads or range endpoints, so the true open count lies between 165 and about 210.

## Not mentioned, outside the match engines (24)

- **career** (4): `01EF:3622`, `01EF:3930`, `01EF:39F7`, `01EF:3A21`
- **competitions** (2): `1B55:3CE5`, `1B55:6EDF`
- **finance** (2): `1B55:2ACF`, `1B55:3714`
- **season** (5): `01EF:03BD`, `01EF:04A4`, `01EF:0572`, `01EF:0E7D`, `01EF:0EA4`
- **squad** (5): `0AB9:BB79`, `0AB9:BBA8`, `0AB9:C056`, `1B55:5975`, `1B55:59C1`
- **unknown** (6): `0006:0112`, `01EF:291E`, `0AB9:9702`, `1B55:1EF4`, `1B55:680B`, `1B55:6835`

## Not mentioned, in the match engines (141) by segment

- `0AB9`: 127
- `1998`: 14

## Method

For each `uncited` row of `week-graph.tsv`: *range* when any `seg_<SEG>_<nn>.asm` source list of a finding gives a range `A-B` (also `A–B`) of the routine's segment that holds the address; else *bare* when the four hex digits stand alone in a finding or doc; else *not mentioned*. The classes are mutually exclusive in that order. The routine addresses are listing addresses (no original byte, rule 14). To redo it, rerun the classification over the current text; the list will shrink as tasks are written.

## Progress

- T265 (F260, #594) read nineteen of the leaves in the match cluster (`0AB9:1C7E` ... `2304`): sixteen of the 165 were unmentioned; the week graph now lists them as cited.
- T266 (F261, #596) read nine routines of segment `1998` (`081B` ... `0E25`), the pitch-map and entity-record helpers.

The lesson of T264 and the docs correction (#590) holds here too: grep `findings/` for an address, and for the ranges of its source lists, before opening a task for a routine.
