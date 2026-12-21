"""T336: the rule of the manager's squad set-up `1B55:68EB(m)` (a model, checked against the routine's machine code).

`rule(name, args, st, script)`: `args` (m,), `st` {'ds': the 64 KiB data segment, 'regions': {'table', 'teams', 'players', 'extra': the bytes the far pointers `DS:D7D2` (the game record), `D7C2` (the 0x3E-byte team records),
`D7BA` (8-byte player records) and `D7BE` (0xF-byte player records) point at}, 'frame', 'ax'}, `script` {stub name: [answers]}: `1B55:5CA9` the index it answers (AX). The stubs' names are `SEG:ADDR`; they answer 0.
`24BC:0203` (a swap of bytes between two far pointers) runs as the listing has it. It returns (None, the calls made in order, the state after).
"""
GAME, TEAMS, PLAYERS, EXTRA = 0xD7D2, 0xD7C2, 0xD7BA, 0xD7BE      # the far pointers in the data segment (the offset word; the segment is the word after it)
MANAGER_CLUB = 0xDCB9                                              # the club of the manager m is the byte `DCB9 + m`
BP = 0xFFE8                                                        # the routine's frame pointer in the harness: the near callees are given it
SEG = {'table': 0x5401, 'teams': 0x4C00}                           # the regions' segments (the harness's)


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def rule(name, args, st, script):
    if name != '68EB':
        raise KeyError(name)
    m = args[0] & 0xFFFF
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def answer(stub):
        return queue[stub].pop(0) if queue.get(stub) else 0

    club = ds[(MANAGER_CLUB + m) & 0xFFFF]
    game = (u16(ds, GAME) + (m * 0x28 & 0xFFFF)) & 0xFFFF                        # this manager's staff words from `+0x30` (word i at `+0x2E + 2 i`)
    team = (u16(ds, TEAMS) + (club * 0x3E & 0xFFFF) - 0x3E) & 0xFFFF           # the club's record: its 20 players' words from the offset 0 (word i at `2 i - 2`)
    level = ds[(0xD885 + club) & 0xFFFF]                                         # the club's level: the row of the position tables

    def tw(i):
        return u16(reg['teams'], team + 2 * i - 2)

    def put_tw(i, value):
        reg['teams'][(team + 2 * i - 2) & 0xFFFF], reg['teams'][(team + 2 * i - 1) & 0xFFFF] = value & 0xFF, value >> 8

    def gw(i):
        return u16(reg['table'], game + 0x2E + 2 * i)

    def player(word):                                                            # the offset of the 8-byte record of the player `word`
        return (u16(ds, PLAYERS) + (word * 8 & 0xFFFF)) & 0xFFFF

    reg['teams'][(team + 0x39) & 0xFFFF] = ds[(0x93F7 + level) & 0xFFFF]
    calls.append(('1B55:6835', SEG['table'], (game + 0x30) & 0xFFFF, BP))
    calls.append(('1B55:6835', SEG['teams'], team, BP))
    for i in range(1, 0x15):                                                     # the staff words move to the club's list when `5CA9` finds a place (non-zero), at the index its second answer gives
        word = gw(i)
        if word:
            calls.append(('1B55:5CA9', SEG['teams'], team))
            if answer('1B55:5CA9') & 0xFFFF:
                calls.append(('1B55:5CA9', SEG['teams'], team))
                put_tw(answer('1B55:5CA9') & 0xFFFF, word)
                reg['table'][(game + 0x2E + 2 * i) & 0xFFFF] = reg['table'][(game + 0x2F + 2 * i) & 0xFFFF] = 0
    for i in range(1, 0x15):                                                     # the words left (no place was found) go to `67E6`
        if gw(i):
            calls.append(('1B55:67E6', SEG['table'], (game + 0x30) & 0xFFFF, i, BP))
    nonzero = [tw(i) for i in range(1, 0x15) if tw(i)]                           # the passes of swaps leave the words that are not zero in order, then the zeros
    for i in range(1, 0x15):
        put_tw(i, nonzero[i - 1] if i <= len(nonzero) else 0)
    for i in range(1, 0xE):                                                      # empty slots 1 ... 13: the position of the slot in the level's formation
        if tw(i) == 0:
            calls.append(('1B55:680B', i, ds[(0x9404 + 0xE * level + i) & 0xFFFF], BP))
    limit = ds[(0xA262 + (reg['teams'][(team + 0x37) & 0xFFFF] - 256 * (reg['teams'][(team + 0x37) & 0xFFFF] > 127))) & 0xFFFF]
    for i in range(0xE, limit + 1):                                              # the slots 14 ... `limit`: the formation row of the byte `DS:0D84 + i`
        if tw(i) == 0:
            calls.append(('1B55:680B', i, ds[(0x9404 + 0xE * level + ds[(0xD84 + i) & 0xFFFF]) & 0xFFFF], BP))
    count = reg['teams'][(team + 0x32) & 0xFFFF]
    for i in range(1, count + 1):                                                # every player's key (+6) takes the byte +7
        record = player(tw(i))
        reg['players'][(record + 6) & 0xFFFF] = reg['players'][(record + 7) & 0xFFFF]
    calls.append(('1B55:7777', SEG['teams'], team, club))
    if reg['players'][(player(tw(1)) + 7) & 0xFFFF]:
        calls.append(('1B55:680B', count + 1, 0, BP))
        a, b = (team + 2 * count - 2) & 0xFFFF, team
        for k in range(2):
            reg['teams'][(a + k) & 0xFFFF], reg['teams'][(b + k) & 0xFFFF] = reg['teams'][(b + k) & 0xFFFF], reg['teams'][(a + k) & 0xFFFF]
    for i in range(1, count + 1):                                                # the keys from the formation, the flags of the players
        record = player(tw(i))
        if i < 0xC:
            reg['players'][(record + 6) & 0xFFFF] = ds[(0x9404 + 0xE * level + i) & 0xFFFF]
        other = (u16(ds, EXTRA) + (tw(i) * 0xF & 0xFFFF)) & 0xFFFF
        reg['extra'][(other + 0xA) & 0xFFFF] = 0
        if reg['extra'][(other + 0xC) & 0xFFFF] > 0 and reg['extra'][(other + 0xD) & 0xFFFF] == 2:
            reg['extra'][(other + 0xD) & 0xFFFF] = 0
        elif reg['extra'][(other + 0xC) & 0xFFFF] == 0 and reg['players'][(record + 1) & 0xFFFF] < 0x12:
            calls.append(('1B55:6557', tw(i)))
    return None, calls, {'ds': ds, 'regions': reg, 'frame': bytearray(st['frame'])}
