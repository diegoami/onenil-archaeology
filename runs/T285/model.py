"""T285: the rule of the routines `1B55:6835`, `1B55:67E6`, `01EF:291E` and `01EF:28E1` (a model, checked against the routines' machine code).

A routine is `rule(name, args, st, script)`: `args` the words in the order pushed except the frame pointer (a far pointer as the pair (segment, offset)), `st` the state {'ds': the 64 KiB data segment, 'regions': {'teams',
'table', 'players', 'p8', 'cols': the bytes the far pointers `DS:D7C2`, `D7D2`, `D7BE`, `D7BA`, `DCC8` point at}, 'frame': the 64 bytes around the caller's frame pointer (the byte at `bp + k` is `frame[32 + k]`), 'ax': AX
at the entry}`. The stubs answer 0. It returns (the value or None, the calls made in order, the state after); `28E1` returns its word.
"""
DS_SEG = 0x2864                                 # the data segment's paragraph: a far pointer into it is `('ds', offset)`
TEAMS, TABLE, PLAYERS, P8, COLS = 0xD7C2, 0xD7D2, 0xD7BE, 0xD7BA, 0xDCC8        # the far pointers in the data segment (the offset word; the segment is the word after it)
NAMES = 0xDCCC                                  # the far pointer to the 11-byte names
BUFFER = 0xDD5C                                 # the far pointer to the screen buffer; `DD58` the second one
MANAGER_CLUB = 0xDCB9                           # the club of the manager m is the byte `DCB9 + m`
SIZES = 0xA262                                  # the squad size of each level
SCREEN = 0xFA0
FRAME = 32
REGION_OF = {0x4C00: 'teams', 0x5400: 'table', 0x6000: 'players', 0x7000: 'p8', 0x8000: 'cols'}      # the segment of each region (the oracle's)


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def far(seg, off):
    return ('ds', off) if seg == DS_SEG else ('ss',) if seg == 0x9000 else ('?', seg, off)


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    frame = bytearray(st['frame'])
    calls = []

    def fw(k):                                      # the word at bp + k of the caller's frame
        return frame[FRAME + k] | frame[FRAME + k + 1] << 8

    def c28e1(w):
        b = reg['cols'][(u16(ds, COLS) + (w << 2 & 0xFFFF)) & 0xFFFF]
        if b == 0:
            return 7
        calls.append(('0EA2', b))
        return 0

    def c67e6(seg, off, i):
        calls.append(('67BD', seg, off, i))
        at = (u16(ds, TEAMS) + (fw(-2) * 0x3E & 0xFFFF) - 0xC) & 0xFFFF
        reg['teams'][at] = (reg['teams'][at] - 1) & 0xFF

    value = None
    if name == '28E1':
        value = c28e1(args[0])
    elif name == '67E6':
        c67e6(*args[0], args[1])
    elif name == '6835':
        seg, off = args[0]
        rec = (u16(ds, TEAMS) + (fw(-2) * 0x3E & 0xFFFF) + 0xFFC2) & 0xFFFF
        for i in range(1, 21):
            level = reg['teams'][(rec + 0x37) & 0xFFFF]
            if ds[(SIZES + level - (256 if level >= 128 else 0)) & 0xFFFF] > reg['teams'][(rec + 0x32) & 0xFFFF]:
                continue
            w = u16(reg[REGION_OF[seg]], off + 2 * i - 2)
            if w == 0:
                continue
            if reg['p8'][(u16(ds, P8) + (w << 3 & 0xFFFF) + 1) & 0xFFFF] < 0x13 or reg['players'][(u16(ds, PLAYERS) + (w * 15 & 0xFFFF) + 0xC) & 0xFFFF] == 0:
                c67e6(seg, off, i)
    elif name == '291E':
        m = args[0]
        calls.append(('052F', ('ds', BUFFER), ('ds', 0x5212)))
        calls.append(('052F', ('ds', BUFFER), ('ds', 0x4EDA)))
        calls.append(('0A12', (u16(ds, BUFFER + 2), u16(ds, BUFFER)), (u16(ds, 0xDD5A), u16(ds, 0xDD58)), SCREEN))
        calls.append(('099B',))
        club = ds[(MANAGER_CLUB + m) & 0xFFFF]
        w = u16(reg['table'], u16(ds, TABLE) + 2 * m + 3)
        calls.append(('041B', c28e1(w), far(u16(ds, NAMES + 2), (u16(ds, NAMES) + (w * 0xB & 0xFFFF)) & 0xFFFF), 1, 1, ('ds', BUFFER)))
        reg['teams'][(u16(ds, TEAMS) + (club * 0x3E & 0xFFFF) - 4) & 0xFFFF] = 0
        calls.append(('368A', m))
        ds[(MANAGER_CLUB + m) & 0xFFFF] = 0
        calls.append(('23B9', club))
    else:
        raise KeyError(name)
    return value, calls, {'ds': ds, 'regions': reg, 'frame': frame}
