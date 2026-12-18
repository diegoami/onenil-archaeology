"""T282: the rule of the routines `1B55:2ACF`, `1EF4`, `3714`, `680B`, `0006:0112` and `0AB9:9702` (a model, checked against the routines' machine code).

A routine is `rule(name, args, st, script)`: `args` the words in the order pushed except the frame pointer (a far pointer as the pair (segment, offset)), `st` the state {'ds': the 64 KiB data segment, 'regions': {'teams',
'table', 'players', 'p8', 'kinds': the bytes the far pointers `DS:D7C2`, `D7D2`, `D7BE`, `D7BA`, `DCD4` point at}, 'frame': the 64 bytes around the caller's frame pointer (the byte at `bp + k` is `frame[32 + k]`), 'ax': AX
at the entry}`. The stubs answer 0. It returns (the value or None, the calls made in order, the state after).
"""
DS_SEG = 0x2864                                 # the data segment's paragraph: a far pointer into it is `('ds', offset)`
TEAMS, TABLE, PLAYERS, P8, KINDS = 0xD7C2, 0xD7D2, 0xD7BE, 0xD7BA, 0xDCD4        # the far pointers in the data segment (the offset word; the segment is the word after it)
NAMES = 0xDCCC                                  # the far pointer to the 11-byte names
BUFFER = 0xDD5C                                 # the far pointer to the screen buffer; `DD58` the second one; `DD64` the colour word
SCREEN = 0xFA0
FRAME = 32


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

    def c1ef4(w, a8, a6):
        calls.append(('0C6F', (w & 0xFF00) | reg['kinds'][(u16(ds, KINDS) + w) & 0xFFFF]))
        calls.append(('039D', ('ss',), a8 & 0xFF, a6 & 0xFF, ('ds', BUFFER)))
        calls.append(('039D', far(u16(ds, NAMES + 2), (u16(ds, NAMES) + w * 0xB) & 0xFFFF), (w * 0xB) & 0xFF00 | a8 & 0xFF, (a6 + 2) & 0xFFFF, ('ds', BUFFER)))

    value = None
    if name == '2ACF':
        seg, off = args[0]
        calls.append(('052F', ('ds', BUFFER), far(seg, off)))
        ds[0xDD64], ds[0xDD65] = 0x0F, 0
        c1ef4(u16(reg['table'], u16(ds, TABLE) + 2 * fw(6) + 3), 0x19, 1)
        calls.append(('0A12', (u16(ds, BUFFER + 2), u16(ds, BUFFER)), (u16(ds, 0xDD5A), u16(ds, 0xDD58)), SCREEN))
    elif name == '1EF4':
        c1ef4(*args)
    elif name == '3714':
        seg, off = args[0]
        for i in range(1, 21):
            w = u16(reg[REGION_OF[seg]], off + 2 * i - 2)
            if w and reg['p8'][(u16(ds, P8) + (w << 3 & 0xFFFF) + 1) & 0xFFFF] > 0x11:
                at = u16(ds, PLAYERS) + (w * 15 & 0xFFFF)
                if reg['players'][(at + 0xC) & 0xFFFF] > 0 and reg['players'][(at + 0xD) & 0xFFFF] != 2:
                    reg['players'][(at + 0xD) & 0xFFFF] = 2
                    frame[FRAME - 2:FRAME] = ((fw(-2) + 1) & 0xFFFF).to_bytes(2, 'little')
    elif name == '680B':
        a8, a6 = args
        calls.append(('6170', fw(-2), a8, a6))
        at = (u16(ds, TEAMS) + (fw(-2) * 0x3E & 0xFFFF) - 0xC) & 0xFFFF
        reg['teams'][at] = (reg['teams'][at] + 1) & 0xFF
    elif name == '0112':
        ds[0xDCE0] = 2 if ds[0xDCE0] == 3 else 3
    elif name == '9702':
        w8, w6 = args
        ah = st['ax'] >> 8
        if w6 & 0xFF:
            calls.append(('052F', ('ds', BUFFER), ('ds', 0x4F20)))
            ah = 0
        calls.append(('345A', w8, ah << 8 | w6 & 0xFF))
        calls.append(('9FD0', far(u16(ds, TEAMS + 2), (u16(ds, TEAMS) + (w8 * 0x3E & 0xFFFF) + 0xFFC2) & 0xFFFF)))
    else:
        raise KeyError(name)
    return value, calls, {'ds': ds, 'regions': reg, 'frame': frame}


REGION_OF = {0x4C00: 'teams', 0x5400: 'table', 0x6000: 'players', 0x7000: 'p8'}      # the segment of each region (the oracle's)
