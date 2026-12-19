"""T313: the rule of the match engine's weekly player steps `1998:11EC`, `13F9`, `14A5` (a model, checked against the routines' machine code).

`rule(name, args, rows, rows15, teams, table, ds, script)`: `args` the words the routine takes (`11EC`: [player, value]; `13F9`: [player]; `14A5`: [player, flag]; the first pushed first), `rows` the 8-byte
rows `DS:D7BA` points at (byte 0 the team, byte 1 the age, byte 2 the limit age), `rows15` the 15-byte rows `DS:D7BE` points at (changed on a copy), `teams` the team records `DS:D7C2` points at, `table` the
bytes `DS:DCC8` points at, `ds` the 64 KiB data segment (not changed), `script` {stub: [answers]} for what the routines call and the model does not compute: `24BC:0D01(n)` (the library's `random(n)`).
It returns (the value, the calls made in order, ds, rows15): the value is the low byte of `11EC` and `13F9`, None for `14A5`.

F194 states the same rules from the listing (`11EC` the clamp, `13F9` the injury step, `14A5` the per-player step); this model is run against the machine code.
"""
CAPS = 0xD72                                 # DS:0D72 + 0 or 1: the caps of a rating (32, 25: the initial data)
YOUNG_MARGIN = 3                             # `11EC`: the age above the limit age plus this chooses the second cap
OLD_AGE = 0x13                               # `11EC`: an age above this is capped by the team
TEAM_SIZE = 0x3E
TEAM_WORD_BACK = 0x12                        # `11EC`, `13F9`: the word at the team record - 0x12 indexes the table of the team's class
TABLE_ENTRY, TABLE_BYTE, TABLE_SHIFT = 4, 2, 5      # the table's entries of 4 bytes; the byte +2 shifted by 5
CLASS_BASE = 0x1B                            # `11EC`: the team's cap is the class + 0x1B
RATING, STATE, DAYS = 7, 8, 0xE              # the bytes of the 15-byte row: the rating, the state, the days
ROW, ROW15 = 8, 15
INJURY_DRAWS = (2, 8)                        # `13F9`: random(2) and random(8)
STEP_DRAWS = ((2, 8), (3, 2))                # `14A5`: with the flag random(2) and random(8); without random(3) and random(2)
TOP = 0x19                                   # `14A5`: below this the rating is raised by 1 after the step


def s8(v):
    v &= 0xFF
    return v - 256 if v >= 128 else v


def w16(b, offset):
    return b[offset & 0xFFFF] + 256 * b[(offset + 1) & 0xFFFF]


def rule(name, args, rows, rows15, teams, table, ds, script):
    rows15 = bytearray(rows15)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    def clamp(who, value):                    # `11EC(who, value)`: a byte
        row = who * ROW
        v = s8(value)
        if v < 1:
            v = 1
        kind = 1 if rows[row + 1] > rows[row + 2] + YOUNG_MARGIN else 0
        if v > ds[CAPS + kind]:
            v = ds[CAPS + kind]
        if rows[row + 1] > OLD_AGE:
            team_class = w16(teams, rows[row] * TEAM_SIZE - TEAM_WORD_BACK)
            cap = (table[(team_class * TABLE_ENTRY + TABLE_BYTE) & 0xFFFF] >> TABLE_SHIFT) + CLASS_BASE
            if v > cap:                       # (v is at least 1 here: the machine's 32-bit compare of a negative never fires)
                v = cap
        return v & 0xFF

    def injury(who):                          # `13F9(who)`: 1 when the days are used up
        base = who * ROW15
        first = ask('0D01', INJURY_DRAWS[0])
        second = ask('0D01', INJURY_DRAWS[1])
        rows15[base + RATING] = clamp(who, s8(rows15[base + RATING]) + first - second)
        team_class = w16(teams, rows[who * ROW] * TEAM_SIZE - TEAM_WORD_BACK)
        spread = (table[(team_class * TABLE_ENTRY + TABLE_BYTE) & 0xFFFF] >> TABLE_SHIFT) + 1
        rows15[base + DAYS] = (rows15[base + DAYS] - ask('0D01', spread)) & 0xFF
        if s8(rows15[base + DAYS]) < 0:
            rows15[base + DAYS] = 0
        return 1 if rows15[base + DAYS] == 0 else 0

    value = None
    if name == '11EC':
        value = clamp(args[0], args[1])
    elif name == '13F9':
        value = injury(args[0])
    elif name == '14A5':
        who, flag = args
        base = who * ROW15
        if s8(rows15[base + STATE]) > 0:
            if flag & 0xFF:
                first = ask('0D01', STEP_DRAWS[0][0])
                second = ask('0D01', STEP_DRAWS[0][1])
                rows15[base + RATING] = clamp(who, s8(rows15[base + RATING]) + second - first)
            else:
                first = ask('0D01', STEP_DRAWS[1][0])
                second = ask('0D01', STEP_DRAWS[1][1])
                rows15[base + RATING] = clamp(who, s8(rows15[base + RATING]) + second - first)
                if s8(rows15[base + RATING]) < TOP:
                    rows15[base + RATING] = (rows15[base + RATING] + 1) & 0xFF
            rows15[base + STATE] = rows15[base + RATING]
        elif injury(who):
            rows15[base + STATE] = rows15[base + RATING]
    else:
        raise ValueError(name)
    return value, calls, bytearray(ds), bytes(rows15)
