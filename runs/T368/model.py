"""T368: the rule of the runtime's VGA routines `24BC:1B83` (graphics-controller mode), `24BC:1B97` (the planar column drawing), `24BC:1BE8` (the glyph line in mode 13h) and of the speaker routines `232A:022E`, `0240`, `0256` (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` as the oracle's entries push them (a far pointer is (segment, offset)), `st` {'ds': the 64 KiB data segment, 'regions': video, table, data, 'frame', 'ax'}, `script` {'in61': [the bytes `in al, 0x61` answers]}.
A port write is ('out', port, value), a port read ('in', port). It returns (None, the calls made in order, the state after). A loop count of 0 (a width or a height of 0) is a 65,536-fold loop in the routine and is not modelled.
"""
VGA_INDEX = 0x3CE           # the graphics controller's index port
VGA_DATA = 0x3CF            # its data port
SPEAKER = 0x61              # the keyboard controller's port: bits 0 and 1 gate the speaker
TIMER_MODE = 0x43
MUTE = 0xA2EC               # DS:A2EC, the byte that mutes the sound
ROW = 0x140                 # the bytes of a line of mode 13h
GLYPH_ROWS = 8
FILL_LINES = 9


def fill(buf, at, count, value):
    """`24BC:0222`: `count` bytes of the low byte of `value` from `at`, the offset wrapping at 64 KiB (a word store at offset 0xFFFF is not run: the harness lets it spill into the next linear byte)."""
    for i in range(count):
        buf[(at + i) & 0xFFFF] = value & 0xFF


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    regions = {k: bytearray(v) for k, v in st['regions'].items()}
    video, table, data = regions['video'], regions['table'], regions['data']
    calls = []
    queue = list(script.get('in61', []))
    if name == 'SET5':
        (v,) = args
        calls += [('out', VGA_INDEX, 5), ('out', VGA_DATA, v & 0xFF)]
    elif name == 'DRAW':
        (_, doff), (_, toff), (_, voff), step, bl, bh, al = args
        bl, bh, al = bl & 0xFF, bh & 0xFF, al & 0xFF
        assert bl
        calls += [('out', VGA_INDEX, 8), ('out', VGA_DATA, 0xFF)]
        video[0xFFFF] = al                                  # the latch load: a write of AL, a read
        di = voff
        columns = data[doff]
        for k in range(columns):
            start = toff + data[doff + 1 + k] * bl
            d = di
            for r in range(bl):
                calls.append(('out', VGA_DATA, table[(start + r) & 0xFFFF]))
                video[d] = bh
                d = (d + step) & 0xFFFF
            di = (di + 1) & 0xFFFF
    elif name == 'GLYPH':
        (_, toff), (_, doff), fg, bg, limit, (_, voff) = args
        fg, bg = fg & 0xFF, bg & 0xFF
        di = voff
        total = 0
        count = data[doff]
        for k in range(count):
            t = (toff + data[doff + 1 + k] * 9) & 0xFFFF
            width = table[t]
            assert width
            total += width
            for row in range(GLYPH_ROWS):
                bits = table[(t + 1 + row) & 0xFFFF]
                for c in range(width):
                    video[(di + ROW * row + c) & 0xFFFF] = (bg, fg)[(bits << c) >> 7 & 1]
            di = (di + width) & 0xFFFF
        for line in range(FILL_LINES):
            fill(video, (voff + total + ROW * line) & 0xFFFF, max(limit - total, 0), bg)
    elif name == 'SOFF' or name == 'SMUTE':
        if not ds[MUTE]:
            calls += [('in', SPEAKER), ('out', SPEAKER, queue.pop(0) >> 2 << 2)]
        if name == 'SMUTE':
            ds[MUTE] = int(not ds[MUTE])
    elif name == 'SON':
        if not ds[MUTE]:
            calls += [('out', TIMER_MODE, 0xB6), ('in', SPEAKER), ('out', SPEAKER, queue.pop(0) | 3)]
    else:
        raise KeyError(name)
    return None, calls, {'ds': ds, 'regions': {k: bytes(v) for k, v in regions.items()}, 'frame': bytearray(st['frame'])}
