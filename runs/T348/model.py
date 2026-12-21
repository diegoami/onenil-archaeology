"""T348: the rule of the result's store `0AB9:E679` (a model, checked against the routine's machine code).

`rule(name, args, st, script)`: `st` {'ds': the 64 KiB data segment, 'regions': {'res', 'cal': the bytes the far pointers `DS:D7CE` (the results) and `DS:D7CA` (the calendar) point at}, 'frame': the 64 bytes around the caller's frame
pointer `f` (the byte at `f + k` is `frame[32 + k]`: the week at `+6`, the index into the list `DS:D4FC` at `-2`, the flags at `-7`, the goals at `-6`, `-5`), 'ax'}, `script` {stub: [answers]}: `1B55:1798` answers its low byte.
The stubs' names are `SEG:ADDR`; they answer 0. `24BC:0203` (a swap) runs as the listing has it. It returns (None, the calls made in order, the state after).
"""
RES, CAL = 0xD7CE, 0xD7CA                       # the far pointers in the data segment (the offset word; the segment is the word after it)
LIST = 0xD4FB                                   # the club of the list position i is the byte `D4FB + i`
FRAME = 32
RES_SEG = 0x4C00                                # the results region's segment (the harness's)
FRAME_POINTER = 0xE000                          # the caller's frame pointer in the harness


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def rule(name, args, st, script):
    if name != 'E679':
        raise KeyError(name)
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    frame = bytearray(st['frame'])
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def answer(stub):
        return queue[stub].pop(0) if queue.get(stub) else 0

    def stub(stub_name, *words):
        calls.append((stub_name, *words))

    week = u16(frame, FRAME + 6)
    club = ds[(LIST + u16(frame, FRAME - 2)) & 0xFFFF]

    def entry(c):                                     # the offset of the calendar entry of the club `c` in the week: its third byte is at `+2`
        return (u16(ds, CAL) + (c * 0xAE & 0xFFFF) + (week * 3 & 0xFFFF) - 0xB1) & 0xFFFF

    def store(c):                                     # `232A:01C5(DS:D086, the result byte of the club in the week)`
        stub('232A:01C5', u16(ds, 0xD086), RES_SEG, (u16(ds, RES) + (c * 0x3A & 0xFFFF) + week - 0x3B) & 0xFFFF)

    def played(at):                                   # the venue byte gets the high nibble 4 (played) unless it holds the tie-break flag 8
        if reg['cal'][(at + 2) & 0xFFFF] >> 4 != 8:
            reg['cal'][(at + 2) & 0xFFFF] = (reg['cal'][(at + 2) & 0xFFFF] & 0xF) + 0x40

    mine = entry(club)
    store(club)
    played(mine)
    opponent = reg['cal'][(mine + 1) & 0xFFFF]
    played(entry(opponent))
    stub('0AB9:E532', club, FRAME_POINTER)
    stub('1998:1126', club, opponent)
    ds[0xD086], ds[0xD087] = ds[0xD087], ds[0xD086]    # `24BC:0203` swaps the two goal bytes
    store(opponent)
    stub('0AB9:E532', opponent, FRAME_POINTER)
    if frame[FRAME - 7]:
        frame[FRAME - 6], frame[FRAME - 5] = 0xFF, 0xFF
    else:
        frame[FRAME - 6], frame[FRAME - 5] = ds[0xD086], ds[0xD087]
    stub('1998:1897', club, frame[FRAME - 5], frame[FRAME - 6])
    stub('1998:1897', opponent, frame[FRAME - 6], frame[FRAME - 5])
    kind = reg['cal'][(mine + 0) & 0xFFFF]
    if kind == 0:
        stub('1B55:2301', club, week)
    elif kind == 6:
        stub('1B55:1798', week)
        if answer('1B55:1798') & 0xFF:
            stub('1B55:24C3', club, week)
    return None, calls, {'ds': ds, 'regions': reg, 'frame': frame}
