"""T328: the rule of the cup ties' winner `1B55:1735` (one leg, F186), `1B55:1ADA` (two legs) and the helpers `17F9`, `1A1C`, `1A8B`, `19CD` (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` the words in the order pushed except the frame pointer (`17F9`'s pointer is the harness's frame, `SS:FP`), `st` {'ds': the 64 KiB data segment, 'regions': {'res', 'cal': the bytes the far pointers
`DS:D7CE` (the results) and `DS:D7CA` (the calendar) point at}, 'frame': the 64 bytes around the caller's frame pointer (the byte at `bp + k` is `frame[32 + k]`), 'ax'}, `script` {} (nothing is stubbed). It returns
(the value: the byte `AL` of `1735`, `1ADA`, `1A1C`; the word `AX` of `1A8B`, `19CD`; None for `17F9`, the calls (none), the state after).
"""
RES, CAL = 0xD7CE, 0xD7CA                       # the far pointers in the data segment (the offset word; the segment is the word after it)
FRAME = 32


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    frame = bytearray(st['frame'])

    def result(club, week):                       # the result byte of the club in the week: the low nibble the goals for, the high nibble the goals against
        return reg['res'][(u16(ds, RES) + (club * 0x3A & 0xFFFF) + week - 0x3B) & 0xFFFF]

    def venue(club, week):                        # the calendar's third byte of the club's week: the high nibble 8 is the tie-break flag
        return reg['cal'][(u16(ds, CAL) + (club * 0xAE & 0xFFFF) + (week * 3 & 0xFFFF) - 0xAF) & 0xFFFF]

    def goals(club, wa, wb):                      # `17F9`: the goals for and against of the two weeks, added bytewise
        return (result(club, wa) & 0xF) + (result(club, wb) & 0xF) & 0xFF, (result(club, wa) >> 4) + (result(club, wb) >> 4) & 0xFF

    def week_of(club, w1, w2, k):                 # `1A8B`, `19CD`: the first week when its calendar entry's low nibble is `k`, else the second
        return w1 if venue(club, w1) & 0xF == k else w2

    def level(club, w1, w2):                      # `1A1C`: the goals tie and the away-goal figures are equal
        f, a = goals(club, w1, w2)
        if f != a:
            return 0
        return 1 if result(club, week_of(club, w1, w2, 0)) & 0xF == result(club, week_of(club, w1, w2, 1)) >> 4 else 0

    value = None
    if name == '1735':
        club, week = args
        value = 1 if result(club, week) & 0xF > result(club, week) >> 4 or venue(club, week) >> 4 == 8 else 0
    elif name == '1ADA':
        club, w1, w2 = args
        f, a = goals(club, w1, w2)
        if f > a:
            value = 1
        elif f == a and result(club, week_of(club, w1, w2, 0)) & 0xF > result(club, week_of(club, w1, w2, 1)) >> 4:
            value = 1
        elif not level(club, w1, w2):
            value = 0
        else:
            value = 1 if venue(club, w2) >> 4 == 8 else 0
    elif name == '1A1C':
        value = level(*args)
    elif name == '17F9':
        club, wa, wb = args[:3]
        frame[FRAME], frame[FRAME + 1] = goals(club, wa, wb)
    elif name in ('1A8B', '19CD'):
        (k,) = args
        value = week_of(u16(frame, FRAME + 0xA), u16(frame, FRAME + 8), u16(frame, FRAME + 6), k)
    else:
        raise KeyError(name)
    return value, [], {'ds': ds, 'regions': reg, 'frame': frame}
