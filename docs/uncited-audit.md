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
- 2026-12-18, after T273 (F268) on `main` at `e006332a`: **31 routines are unmentioned** (140 at the audit): 7 in the match area (`0AB9:7E73`, `7EBE`, `7EF0`, `8256`, `8354`, `88DA`, `95D1`: T281 is on them) and 24 in other areas (career `01EF:3622`, `3930`, `39F7`, `3A21`; season `01EF:03BD`, `04A4`, `0572`, `0E7D`, `0EA4`; competitions `1B55:3CE5`, `6EDF`; squad `0AB9:BB79`, `BBA8`, `C056`, `1B55:5975`, `59C1`; finance `1B55:2ACF`, `3714`; unknown `0006:0112`, `01EF:291E`, `0AB9:9702`, `1B55:1EF4`, `680B`, `6835`: T276 and T279 are for them).
- 2026-12-19, after T292 (F287) on `main` at `878a0b9d`: **7 routines are unmentioned** (31 the day before): the 7 match routines are read by T281 (F276, #637), the four career routines by T276 (F271, #639), the squad routines by T279 (F274, #644), the finance and unknown-area routines by T282 (F277, #649: `1B55:2ACF`, `3714`, `680B`, `1EF4`, `0006:0112`, `0AB9:9702`) and T285 (F280, #650: `1B55:6835`, `67E6`, `01EF:291E`, `28E1`). What is left: season `01EF:03BD`, `04A4`, `0572`, `0E7D`, `0EA4` and competitions `1B55:3CE5`, `6EDF` (T291 or the next free number of the T mod 3 = 0 block; `0AB9:B0F5` is T288, in progress). The "mentioned but not read" class is under way: T289 (F284, #645) classified the 36 bare mentions of `0AB9:0000-5FFF` and `1998` (1 read, 13 partly read, 14 not read, 8 other number) and read eleven leaves; T292 (F287, #651) read eight routines of the event queue and the scene set-up. Left in that class: `4267`, `40C3`, `448C`, `4BE5`, `4AB1` (T295) and `1998:0F06`, `10CA`, `0F7E`; `1998:015A` (sound ports) is not feasible in the harness; T284 (F279) takes `0AB9:6000` and above.
- **The next frontier is the "bare address only" class**: 97 of the graph's 282 uncited routines (83 in the match area) are named in a finding without being read (a passing mention, a "not read", or an observed call in a trace), and 154 are covered by a source-list range. A mention is not a reading: the next tasks classify each bare mention (read, partly read, not read) and read the ones no finding reads.

The lesson of T264 and the docs correction (#590) holds here too: grep `findings/` for an address, and for the ranges of its source lists, before opening a task for a routine.
