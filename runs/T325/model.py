"""T325: the rule of the board's verdict and counter `01EF:29CE` and the expectation `1B55:26BD` (a model, checked against the routines' machine code).

A routine is `rule(name, args, st, script)`: `args` the words in the order pushed, `st` the state {'ds': the 64 KiB data segment, 'regions': {'table': the bytes `DS:D7D2` points at (the game record), 'teams': those `DS:D7C2`
points at (0x3E-byte team records), 'cls': those `DS:DCC8` points at (4-byte club records)}}, `script` {stub: [answers]} (none is asked: `01EF:291E`, the manager's leaving screen of F280, is a stub that records its word).
It returns (the value or None, the calls made in order, the state after); `26BD` returns a word.
"""
TABLE, TEAMS, CLASSES = 0xD7D2, 0xD7C2, 0xDCC8            # the far pointers in the data segment (the offset word)
HELD = 0xDCB9                                              # DS:DCB9 + i: manager i's club (a byte; 0: none)
EXPECT = 0x101C                                            # DS:101C + a signed byte: the table `26BD` reads
TEAM = 0x3E                                                # the team record's size
SWITCH = 0xF3                                              # table byte 0xF3: 0 = the routine does nothing
ENTRY, ENTRY_AT = 3, 0x18                                  # table + 0x18 + 3 i: manager i's 3 bytes (the expectation, a counter, the week)
COUNTER_CAP = 0x14                                         # the counter counts up to this
FINAL_WEEK = 0x3A                                          # the week at which the counter's verdict is `0x3A`
TEAM_LIMIT, TEAM_MIN = 8, 3                                # team record - 8: a byte that must be above 3 for the dismissal
BONUS = 5                                                  # the dismissal needs the expectation above the club's by more than this
SKILL_AT, SPREAD_AT, FULL = 0x36, 0x37, 0x11              # `26BD`: team record - 0x3E + 0x37 (an index byte, signed), + 0x36 (a byte), 0x11


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def s8(b):
    return b - 256 if b >= 128 else b


def expectation(ds, reg, club):
    """`26BD(club)` as a number (negative when the skill is above 0x11 + the table byte; the routine returns it as a word): 0x11 - (the byte at team - 0x3E + 0x36) + DS:101C[signed byte at team - 0x3E + 0x37]."""
    team = u16(ds, TEAMS) + club * TEAM - TEAM
    index = s8(reg['teams'][(team + SPREAD_AT) & 0xFFFF])
    return FULL - reg['teams'][(team + SKILL_AT) & 0xFFFF] + ds[(EXPECT + index) & 0xFFFF]


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    calls = []
    table = u16(ds, TABLE)
    if name == '26BD':
        return expectation(ds, reg, args[0]) & 0xFFFF, calls, {'ds': ds, 'regions': reg}
    if name != '29CE':
        raise KeyError(name)
    i = args[0]
    tb = reg['table']
    at = table + ENTRY * i + ENTRY_AT
    club = ds[(HELD + i) & 0xFFFF]
    if tb[table + SWITCH] == 0 or club == 0:
        return None, calls, {'ds': ds, 'regions': reg}
    if tb[at + 1] < COUNTER_CAP:
        tb[at + 1] += 1
        return None, calls, {'ds': ds, 'regions': reg}
    if tb[table] == tb[at + 2]:
        tb[at] = expectation(ds, reg, club) & 0xFF
        return None, calls, {'ds': ds, 'regions': reg}
    if tb[table] != FINAL_WEEK:
        return None, calls, {'ds': ds, 'regions': reg}
    if tb[at] <= expectation(ds, reg, club) + BONUS:
        return None, calls, {'ds': ds, 'regions': reg}
    if reg['teams'][(u16(ds, TEAMS) + club * TEAM - TEAM_LIMIT) & 0xFFFF] <= TEAM_MIN:
        return None, calls, {'ds': ds, 'regions': reg}
    calls.append(('291E', i))
    who = u16(tb, table + 2 * i + 3)
    cell = u16(ds, CLASSES) + ((ds[(HELD + who) & 0xFFFF] << 2) & 0xFFFF) + 2
    reg['cls'][cell & 0xFFFF] = ((reg['cls'][cell & 0xFFFF] >> 1) + 1) & 0xFF
    return None, calls, {'ds': ds, 'regions': reg}

