# F09 The match's four ratings per side sum player values by position class, with a staff bonus and a flag-controlled ÷16 or ÷64 bonus; the six-week corpus reproduces 24,085 scalar values in 16,795 records

- **Status**: proposed
- **Task**: T09 (#43)
- **Edition**: 96.
- **Sources**: `static/1-0-exe/ratings.md` (the formula, with listing addresses); run records
  `runs/T09/T09-r0001`…`r0006` (`tools/static/ratings.py --run`, from the start states of
  `T04-week-r0012`…`r0017`, the six distinct weeks of F08); `tools/static/ratings.py --check runs/T09`.

## Answer

1. `[confirmed]` `0AB9:D983`'s four values per side (F07) are set by `1B55:50EB(club, side, flag)` as
   stated in `ratings.md`: each of the club's 11 first-team players' value `1B55:4B4A`, plus the
   club's bonus `1B55:4A37` when non-zero, goes to value 0..3 by the class table `DS:12BE` of his
   position byte (r8 +6), in halves to two adjacent values for codes 3, 4 and 9..11; a set flag adds
   w / `DS:12CC`[club byte +0x37 = 0] (16 or 64) to each value w.
2. `[confirmed]` `1B55:4B4A`: 0 for a player `1B55:4F89` rejects; else r8 +4 − 62 + r15 +8, then
   + r15 +6 when that signed byte is below 32, else −v/16 (mode set, r8 +7 = 0) or +16 (r8 +7 = 0),
   clamped to 0..256, halved when `1B55:4F05` says so. `1B55:4A37`: 16 plus two staff records' byte
   +2, shifted right 5 and 4.
3. `[confirmed]` In the six weeks' managed matches the formula reproduces every value the original
   computed: 12,614 player values, 2,495 bonuses, 1,128 sides' four values, and the eight values at
   each of 558 `D983` entries: 16,795 records containing 24,085 scalar values, 0 differ. The original
   checker called the record count “values”; the scalar count is 12,614 + 2,495 + 4×1,128 + 8×558.
4. `[derived]` With F07's contests and the classes: value 0 is the goalkeeper's, 1 the defence's, 2 the
   midfield's, 3 the attack's; a chance is midfield against midfield, then attack against defence,
   then attack against the goalkeeper.
5. `[confirmed]` In all six weeks the flag is set for side 0 (the club `DS:D6E6`, by `DD02`'s calls) and
   never for side 1, and the club byte +0x37 is never 0 (divisor 16). The league matches of weeks 5
   and 6 run 95 steps of `DD02`, the friendlies 92.

## Not exercised by the six weeks

The +16 branch, the clamps, the halving of `4F05` and the divisor 64 (`ratings.md`): the formula there
is the listing's, not checked against a computed value. What `4F89` and `4F05` test is read in the
decompile only; their results were recorded, not recomputed.

## Open

- Which club is side 0 (home, or the managed club), and what the flag `DS:0D29` is.
- What the staff records and the player fields r8 +4, r15 +6, r15 +8 are, in the game's terms.

> **Pointer (F500, T505, 2026-12-22):** `1B55:4A37` was run as machine code: 16 plus the two staff bytes shifted right by 5 and by 4. See [F500](F500.md).

[T474, F469] `1B55:50EB` is read against its machine code by F469: the class table `DS:12BE` gives each player a group `t` (below 4: the rating `t`; otherwise the value halved into the ratings `t - 3` and `t - 2`), `4A37`'s bonus is added to a non-zero `4B4A` value, a non-zero flag adds each rating divided by `DS:12CC` (or `12CD`). This confirms item 1 above; `1B55:4F05` (the "mismatched player" flag of item 2) is read there too.
