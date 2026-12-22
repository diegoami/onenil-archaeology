# F07 The managed match's 5,853 draws come from 13 sites; 5,158 of them are D983's three contests a chance, in which three won contests make a goal

- **Status**: proposed
- **Task**: T07 (#39)
- **Edition**: 96.
- **Sources**: `static/1-0-exe/drawsites.tsv` (`tools/static/drawsites.py` on
  `traces/T06/cf7eb2d04211ba88-week-r0003.jsonl`, F06), `static/1-0-exe/match-structure.md`, the
  listing `static/1-0-exe/code/` and decompile `static/1-0-exe/decompiled/` at `dd1eff1` (F02).

## Answer

1. `[confirmed]` In week 1 of SAVE1 (a friendly, Watch match off), the managed club's match
   (`0AB9:E1F2`'s call, draws 0–5,852) draws from 13 sites in 7 routines: `0AB9:19CA` (255),
   `0AB9:86E9` (1), `1B55:2735` (2), `0AB9:D983` (5,158), `0AB9:DD02` (432), `0AB9:5083` (2),
   `0AB9:A34D` (3) (`drawsites.tsv`; every draw of the match is in exactly one row).
2. `[confirmed]` `0AB9:D983(k)` (`D983`–`DA3D`): for each of k chances and each side s, contest 1
   draws random(`DS:D67C`[1−s]) then random(`DS:D67C`[s]); if s's draw is higher (`cmp ax,dx; jle`,
   a tie is lost), contest 2 draws random(`DS:D678`[1−s]) and random(`DS:D680`[s]); if won, contest 3
   draws random(`DS:D674`[1−s]) and random(`DS:D680`[s]); if won, the byte `DS:D086 + s` gains 1.
   In the trace its 6 sites drew 1,472, 1,472, 739, 739, 368 and 368 times.
3. `[confirmed]` `D983`'s k is the byte `DS:0CFE[DS:D0AC = 15]` (8 or 11); its only caller in the
   match is `0AB9:DD02`, reached `E1F2` → `E008` → `7D86` → `7C3F` → `DD02` (calls.tsv). `[derived]` In
   the trace `D983` ran 92 times (1,472 / (8 chances x 2 sides)).
4. `[confirmed]` `DD02`'s own draws: its outer side loop (`DD7C`–`DDA1`, `DF2C`–`DF32`) enters
   the minute-fill body when that side's byte at `DS:D086`/`D087` exceeds its saved score byte;
   it first subtracts that saved score from the selected side's byte. Each entered pass then fills
   **both** sides' minute tables (`DDA5`–`DDFE`): for side index b = 1, 2, and j = 1 through that
   side's current byte at `DS:D085+b`, draw random(`DS:0D00`[`DS:D0AC` = 15]) (90 or 120) and store
   the result at `SS:BP + 11*b + j − 0x26` (`DDDF`–`DDEF`). Thus a later outer-side pass can fill
   both tables again; this is not one draw per final goal. The trace has 430 minute draws at
   `DDE4` and two scorer draws at `DE5C`. For a minute equal to `DS:D0B2` (`DE32`–`DE44`),
   random(30) selects a slot from the 30 bytes `DS:0CE0`–`0CFD` (`DE55`–`DE5E`, index 1–30 plus
   `0CDF`), redrawn until `1B55:4F89` accepts the player (`DE67`–`DE94`). `[derived]` the stored
   minute and scorer's squad slot; the slot table weights slots 9–11 most heavily.
5. `[derived]` The match's result (Watch match off) is decided by `D983`: goals come only from three
   contests won in a row. Which of the four arrays is goalkeeper, defence, midfield and attack is
   not read; by the pre-match screen's four ratings, contest 1 would be midfield against midfield,
   2 attack against defence, 3 attack against the goalkeeper.

## Open

- Where `DS:D674`–`D680` are set (`1B55:50EB` is called before each `D983`), and from which player
  and club fields; what `0AB9:7C3F`'s loop counts (92 steps); the uses of the table `19CA` fills,
  of the coin flips at `8750` and `5190`, of `A34D`'s set and of `1B55:2735`'s draw.
- The watched match (Watch match on): another path, not traced yet.

[T497 (F492): the slot table `DS:0CE0..0CFD` is run as machine code: slots 2 to 11 with the weights 1, 1, 1, 2, 2, 2, 3, 6, 6, 6 of 30; the goals by slot and position in the corpus, human club against computer clubs, are in F492.]
