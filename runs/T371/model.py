"""T371: three small routines of the watched engine: a model checked against their machine code (`small_oracle.py`).

`data` is the data segment's whole image; `stack` a dict {offset: byte} of the stack segment the routine reads and writes (the frame `base` of its caller). Each function returns (the calls the stubs see, the result,
the bytes it wrote in the stack or the data).
"""


def wrapper(byte):
    """`1E14(byte)`: `0F94(byte, 0, 0, 1)`."""
    return [('f94', (byte & 0xFF, 0, 0, 1))], None, {}


def placer(data, stack, base, hi, lo, values):
    """`1000(base, hi, lo)`: for each of the 4 tables (`i`) and each frame byte `j` from 11 down to 2: the byte `v = stack[base + j - 0x1d]` in `lo .. hi` (unsigned words) names the table's character
    `DS:09B0 + 14 i + v`; the position `k` of that character in the string at `base - 0x10`, plus 1, above 1 moves the byte: `stack[base + k - 0x11] = 0`, `stack[base + j - 0x1d] = 0`, `stack[base + k - 0x29] = j`."""
    stack = dict(stack)
    events = []

    for i in range(1, 5):
        for j in range(11, 1, -1):
            v = stack[base + j - 0x1d]
            if v < lo or v > hi:
                continue
            events.append(('char', (data[(0x9B0 + 14 * i + v) & 0xFFFF],)))
            events.append(('pos', ((base - 0x10) & 0xFFFF,)))
            k = (values['pos'].pop(0) + 1) & 0xFFFF
            if k <= 1:
                continue
            stack[base + k - 0x11] = 0
            stack[base + j - 0x1d] = 0
            stack[base + k - 0x29] = j
    return events, None, stack


def best(state, data, side, values):
    """`13B8(side)`: of the available players (1B55:4F89 = 0) of the club `DS:D6E4[side]` the first with the highest `1B55:4EBF` value (the value is asked again for the one kept); the answer is the last kept (none: unspecified)."""
    club = data[0xD6E4 + 2 * (side & 0xFF)]                                         # the word's low byte: a club number is below 256
    rec = state['clubs'][club]
    events = []
    kept, current = None, 0xFFFF
    for i in range(1, 12):
        pid = rec[2 * i - 2] | rec[2 * i - 1] << 8
        events.append(('avail', (pid,)))
        if values['avail'].pop(0) & 0xFF:
            continue
        events.append(('value', (pid,)))
        v = values['value'].pop(0) & 0xFFFF
        if (current ^ 0x8000) - 0x8000 < v:
            kept = pid
            events.append(('value', (pid,)))
            current = values['value'].pop(0) & 0xFFFF
    return events, kept, {}
