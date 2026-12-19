"""T294: the rule of the routines `06E8:0596`, `1B55:53C6` and `1B55:19CD` (a model, checked against the routines' machine code).

A routine is `rule(name, args, st, script)`: `args` the words in the order pushed except the frame pointer, `st` the state {'ds': the 64 KiB data segment, 'regions': {'teams', 'table', 'players', 'fin', 'cal': the bytes the far
pointers `DS:D7C2`, `D7D2`, `D7BE`, `DCC4`, `D7CA` point at}, 'frame': the 64 bytes around the caller's frame pointer (the byte at `bp + k` is `frame[32 + k]`), 'ax': AX at the entry}. The stubs (`232A:00D5`, `00F8`)
answer 0. It returns (the value or None, the calls made in order, the state after); `19CD` returns a word.
"""
TEAMS, TABLE, PLAYERS, FIN, CAL = 0xD7C2, 0xD7D2, 0xD7BE, 0xDCC4, 0xD7CA     # the far pointers in the data segment (the offset word; the segment is the word after it)
MANAGER_CLUB = 0xDCB9                           # the club of the manager m is the byte `DCB9 + m`
LEVEL_VALUES = 0x2FE                            # the bytes indexed by the club's level (a signed byte)
FRAME = 32


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    frame = bytearray(st['frame'])
    calls = []

    def fw(k):                                      # the word at bp + k of the caller's frame
        return frame[FRAME + k] | frame[FRAME + k + 1] << 8

    def put_dword(at, value):
        for i in range(4):
            reg['fin'][(at + i) & 0xFFFF] = value >> (8 * i) & 0xFF

    value = None
    if name == '0596':
        at = u16(ds, FIN) + (args[0] * 0x5E & 0xFFFF) - 0x5E
        if reg['table'][u16(ds, TABLE) & 0xFFFF] % 6:
            put_dword(at + 0xE, 0)
        else:
            club = ds[(MANAGER_CLUB + reg['table'][(u16(ds, TABLE) + 4) & 0xFFFF]) & 0xFFFF]
            rec = u16(ds, TEAMS) + (club * 0x3E & 0xFFFF) - 0x3E
            level = reg['teams'][(rec + 0x37) & 0xFFFF]
            amount = ds[(LEVEL_VALUES + level - (256 if level >= 128 else 0)) & 0xFFFF] * 1000 & 0xFFFFFFFF
            extra = (0x11 - reg['teams'][(rec + 0x36) & 0xFFFF]) * 1000 & 0xFFFF
            put_dword(at + 0xE, amount + extra & 0xFFFFFFFF)
    elif name == '53C6':
        rec = (u16(ds, PLAYERS) + (args[0] * 15 & 0xFFFF) + 0xA) & 0xFFFF
        seg = u16(ds, PLAYERS + 2)
        calls.append(('00D5', 8, seg, rec))
        calls.append(('00F8', 4, seg, rec))
    elif name == '19CD':
        at = u16(ds, CAL) + (fw(0xA) * 0xAE & 0xFFFF) + 3 * fw(8) + 0xFF4F
        value = fw(8) if reg['cal'][(at + 2) & 0xFFFF] & 0xF == args[0] else fw(6)
    else:
        raise KeyError(name)
    return value, calls, {'ds': ds, 'regions': reg, 'frame': frame}
