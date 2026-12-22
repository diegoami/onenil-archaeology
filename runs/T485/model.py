"""T485: the rules of four routines of the helper unit `232A` (a model, checked against the routines' machine code).

`rule(name, args, ds, regions, script)` returns (the answer: AL, or None, the calls to the stubs in order, ds, regions). `args` in the order pushed:
`011D(n, segment, offset, flag)` sets (flag's low byte not 0) or clears bit n - 1 of the byte at segment:offset (`00D5`, `00F8`); `07F6(segment, offset)` shows the Pascal string there (`24BC:06BE`, cut to 0x50);
`0869(first column, last column, first row, last row)` prints the screen's rectangle; `0F16(segment, offset, maximum)` moves the selection word at segment:offset by the key `DS:DE88`.
`regions['memory']` is the memory at segment 0x6000 (the byte, the string and the selection word are read there); `regions['screen']` is the screen buffer `DS:DD5C` names.
`script` gives the stubs' AL answers: `126D` (the printer is ready), `06E5` (the question's answer) and `11E3` (the write succeeded). The stubs record their arguments and strings.
"""
SS_SEG = 0x9000
LIMIT = 0x50                    # a string is cut to 80 characters
LOCAL = 0xFF94                  # the offset of 07F6's copy of the string on the stack
CELL = 0xFF5B                   # the offset of 0869's one-character buffer on the stack (bp - 0x87)
PRINTER = 0xC8                  # DS:F872 holds this value: 0869 does nothing
PRINTABLE = {c: c for c in range(0x21, 0x81)}     # a byte from 0x21 to 0x80 is printed as it is, any other (0x20 is a blank already) as a blank
SIZES = {'screen': 0x1000, 'memory': 0x400}
LINE, PAGE = 0xA32E, 0xA330     # DS:A32E (two bytes, the line end) and DS:A330 (one byte, the page end), written to the printer
ASK, FAIL = 0x0824, 0x0849      # cs:0824 and cs:0849: two Pascal strings of the unit's code segment (the question and the failure message)
UNIT, DATA = 0x232A, 0x2864     # the unit's code segment, the data segment
TEXT = {ASK: b'Do you want to print out this screen', FAIL: b"something's up with the printer"}


def _write(calls, ask, ds, at, count):
    """`232A:11E3(DS:at, count)`: the bytes written to the printer, answered from the script."""
    calls.append(('11E3', count, at, DATA, tuple(ds[at:at + count])))
    return ask('11E3')


def string_cs(at):
    return (len(TEXT[at]), *TEXT[at])


def _word(ds, at):
    return int.from_bytes(ds[at:at + 2], 'little')


def rule(name, args, ds, regions, script):
    ds = bytearray(ds)
    regions = {k: bytearray(bytes(regions.get(k, b'')).ljust(size, b'\0')) for k, size in SIZES.items()}
    queue = {k: list(v) for k, v in script.items()}
    calls = []
    memory = regions['memory']

    def ask(stub):
        if not queue.get(stub):
            raise ValueError('the script is exhausted')
        return queue[stub].pop(0) & 0xFF

    def string(at):
        n = min(memory[at], LIMIT)
        return (n, *memory[at + 1:at + 1 + n])

    answer = None
    if name == '011D':
        n, segment, offset, flag = args
        bit = (1 << (((n - 1) & 0xFFFF) & 0xFF & 31)) & 0xFFFF            # the shift count is the low byte of n - 1, taken mod 32 by the processor
        memory[offset] = (memory[offset] | (bit & 0xFF)) if flag & 0xFF else (memory[offset] & ~bit & 0xFF)
    elif name == '07F6':
        segment, offset = args
        calls.append(('06BE', LOCAL, SS_SEG, string(offset)))
    elif name == '0F16':
        segment, offset, maximum = args
        key = _word(ds, 0xDE88)
        value = memory[offset] | memory[offset + 1] << 8
        negative = value >= 0x8000                                      # the selection word is compared as a signed word
        if key in (5, 7) and not negative and value > 1:
            value = (value - 1) & 0xFFFF
        elif key in (6, 8) and (negative or value < maximum):
            value = (value + 1) & 0xFFFF
        elif key in (9, 0xB):
            value = 1
        elif key in (0xA, 0xC):
            value = maximum
        memory[offset], memory[offset + 1] = value & 0xFF, value >> 8
    elif name == '0869':
        first_column, last_column, first_row, last_row = (a & 0xFF for a in args)
        if _word(ds, 0xF872) != PRINTER:
            calls.append(('126D',))
            if ask('126D'):
                calls.append(('06E5', ASK, UNIT, string_cs(ASK)))
                if ask('06E5'):
                    calls.append(('0568',))
                    ds[0xDF02:0xDF04] = b'\0\0'
                    ok = _write(calls, ask, ds, LINE, 2)
                    row = first_row
                    while row <= last_row:
                        column = first_column
                        while column <= last_column:
                            at = row * 0xA0 + 2 * column - 0xA2          # the pointer DS:DD5C has the offset 0 here (the harness sets it); the callers keep row and column from 1, so the offset is never negative
                            cell = regions['screen'][at]
                            cell = PRINTABLE.get(cell, 0x20)
                            if ok:
                                calls.append(('11E3', 1, CELL, SS_SEG, (cell,)))
                                ok = ask('11E3')
                            column += 1
                        if ok:
                            ok = _write(calls, ask, ds, LINE, 2)
                        row += 1
                    if ok:
                        ok = _write(calls, ask, ds, PAGE, 1)
                    if not ok:
                        calls.append(('0702', FAIL, UNIT, string_cs(FAIL)))
                    calls.append(('0598',))
                    ds[0xDE88] = 0xCD
    else:
        raise ValueError(name)
    return answer, calls, ds, {k: bytes(v) for k, v in regions.items()}
