"""T279: the rule of the squad routines `0AB9:BB79`, `BBA8`, `C056` and `1B55:5975`, `59C1` (a model, checked against the routines' machine code).

A routine is `rule(name, args, st, script)`: `args` the words in the order pushed except the frame pointer (a far pointer as the pair (segment, offset)), `st` the state {'ds': the 64 KiB data segment, 'regions':
{'players', 'table', 'teams': the bytes the far pointers `DS:D7BE`, `D7D2`, `D7C2` point at}, 'frame': the 32 bytes below the caller's frame pointer (the byte at `bp - k` is `frame[32 - k]`)}, `script` {stub: [answers]} for
what the routines call and the model does not compute (`232A:099B`: a key, the next scripted byte goes to `DS:DE88`). It returns (the value or None, the calls made in order, the state after).
"""
PLAYERS, TABLE, TEAMS = 0xD7BE, 0xD7D2, 0xD7C2   # the far pointers in the data segment (the offset word; the segment is the word after it)
KEY = 0xDE88
DS_SEG = 0x2864                                 # the data segment's paragraph: a far pointer into it is `('ds', offset)`
SCREEN = 0xFA0                                  # the bytes `26C9:0A12` is given: 80 x 25 x 2
BUFFER = 0xDD5C                                 # the far pointer to the screen buffer (`DD5C` offset, `DD5E` segment); `DD58`, `DD5A` the second one
FRAME = 32
REGION_OF = {0x6000: 'players', 0x5400: 'table', 0x4C00: 'teams'}      # the segment of each region (the oracle's)


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    frame = bytearray(st['frame'])
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def below(k):                                   # the byte at bp - k of the caller's frame
        return frame[FRAME - k]

    def c034b(extra, t, n):                         # `24BC:034B(buffer + extra + 2 t, 0x70, n)`
        calls.append(('034B', (u16(ds, BUFFER + 2), (u16(ds, BUFFER) + 2 * t + extra) & 0xFFFF), 0x70, n))

    def c5975(seg, off):
        for i in range(1, 21):
            w = u16(reg[REGION_OF[seg]], off + 2 * i - 2)
            if w and reg['players'][(u16(ds, PLAYERS) + (w * 15 & 0xFFFF) + 0xD) & 0xFFFF] == 3:
                frame[FRAME - 6:FRAME - 4] = ((u16(frame, FRAME - 6) + 1) & 0xFFFF).to_bytes(2, 'little')

    value = None
    if name == 'BB79':
        c034b(0x3BE, ds[0xCAD + below(0xE)], 1)
    elif name == 'BBA8':
        b = below(2)
        c034b(0x77E, ds[(0xCB4 + b - (256 if b >= 128 else 0)) & 0xFFFF], b + 2)
    elif name == 'C056':
        seg, off = args[0]
        calls.append(('052F', ('ds', BUFFER), ('ds', off) if seg == DS_SEG else ('?', seg, off)))
        calls.append(('052F', ('ds', BUFFER), ('ds', 0x4EDA)))
        calls.append(('0A12', (u16(ds, BUFFER + 2), u16(ds, BUFFER)), (u16(ds, 0xDD5A), u16(ds, 0xDD58)), SCREEN))
        calls.append(('099B',))
        keys = queue.get('099B', [])
        if keys:
            ds[KEY] = keys.pop(0)
    elif name == '5975':
        c5975(*args[0])
    elif name == '59C1':
        frame[FRAME - 6:FRAME - 4] = b'\0\0'
        table = u16(ds, TABLE)
        m = reg['table'][(table + 4) & 0xFFFF]
        c5975(0x4C00, (u16(ds, TEAMS) + ds[(0xDCB9 + m) & 0xFFFF] * 0x3E + 0xFFC2) & 0xFFFF)
        c5975(0x5400, (table + m * 0x28 + 0x30) & 0xFFFF)
        value = int(u16(frame, FRAME - 6) >= 0xB)
    else:
        raise KeyError(name)
    return value, calls, {'ds': ds, 'regions': reg, 'frame': frame}
