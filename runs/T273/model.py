"""T273: the rule of the routines `0AB9:A5BE`, `A613`, `A741`, `A7BB`, `AC52`, `B52C`, `C358`, `C4B3`, `E4CA`, `E532`, `0060`, `0020` and `1998:0085`, `0273` (a model, checked against the routines' machine code).

A routine is `rule(name, args, st, script)`: `args` the words in the order pushed, `st` the state {'ds': the 64 KiB data segment, 'regions': {the bytes the far pointers of the data segment point at: rows (`D7BA`, 8 bytes a row),
rows15 (`D7BE`), teams (`D7C2`), lineup (`D7CA`), table (`D7D2`), club (`DCC0`)}, 'frame', 'frame2': the windows of the parent's frame and its child's (32 bytes below `bp`, 32 above), 'lst': the bytes of the segment the list
far pointer (`frame + 6`) names, 'fill': those the fill far pointer (`frame - 0xA`) names}, `script` {stub: [answers]} for what the routines call and the model does not compute: `1B55:4F89(id)`, `1B55:36B5(n)`,
`0AB9:C0A3`, `10B9`, `24BC:0702` and `26B8:007C`. It returns (the byte or word the routine returns or None, the calls made in order, the state after).

The offsets of the far pointers are read from the data segment (their words), the list's and the fill region's from the frame; the model holds only the listing's own constants.
"""
FL = 0x20                                  # the bytes of a frame window below `bp`
PTR = {'rows': 0xD7BA, 'rows15': 0xD7BE, 'teams': 0xD7C2, 'lineup': 0xD7CA, 'table': 0xD7D2, 'club': 0xDCC0}      # the far pointers in the data segment (the offset word)
MESSAGE = "Your chairman won't let you"      # the string at `0AB9:C33C`
SCORE = (0xD086, 0xD087)                     # two bytes: the second is the high byte of the word `E4CA` pushes
ROLE_ROW, ROLE_BYTE = 8, 6                   # `DS:D7BA` + 8 id + 6
SLOTS = 11
REPLACE_TABLES = (0xC67, 0xC6D)              # the roles `A613` counts against their limits
FILL_TABLE, LAYOUT_TABLE = 0x95A, 0x8DC


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def s8(v):
    v &= 0xFF
    return v - 256 if v & 0x80 else v


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    lst, fill = bytearray(st['lst']), bytearray(st['fill'])
    frame, frame2 = bytes(st['frame']), bytes(st['frame2'])
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    def fw(window, k):
        return window[FL + k] | window[FL + k + 1] << 8

    def row(pid):
        return (u16(ds, PTR['rows']) + ROLE_ROW * pid + ROLE_BYTE) & 0xFFFF

    def role(pid):
        return reg['rows'][row(pid)]

    def ident(i):
        return u16(lst, fw(frame, 6) + 2 * i - 2)

    def ok(pid):                                 # `1B55:4F89` answers 0 (its low byte)
        return ask('4F89', pid) & 0xFF == 0

    def a5be():
        for i in range(2, SLOTS + 1):
            pid = ident(i)
            if ok(pid):
                reg['rows'][row(pid)] = 0
                return

    def a613(w):
        counts = {}
        for i in range(1, SLOTS + 1):
            pid = ident(i)
            if ok(pid):
                counts[role(pid)] = (counts.get(role(pid), 0) + 1) & 0xFF
        chosen = 0
        for j in range(2 if w == 2 else 1, 6):
            r = ds[REPLACE_TABLES[0] + j]
            if counts.get(r, 0) > ds[REPLACE_TABLES[1] + j]:
                chosen = r
                break
        if chosen:
            for i in range(1, SLOTS + 1):
                pid = ident(i)
                if role(pid) == chosen and ok(pid):
                    reg['rows'][row(pid)] = w & 0xFF
                    break

    def a741():
        for i in range(1, SLOTS + 1):
            pid = ident(i)
            if ok(pid) and 3 <= role(pid) <= 4:
                reg['rows'][row(pid)] = 2

    def a7bb():
        for i in range(1, SLOTS + 1):
            pid = ident(i)
            if 9 <= role(pid) <= 0xB and ok(pid):
                reg['rows'][row(pid)] = 0xD
                return

    def ac52(p):
        if p == 0:
            return
        base = (u16(ds, PTR['rows']) + 8 * p) & 0xFFFF
        if reg['rows'][base + 1] > 0x11:
            reg['rows'][base + 6] = reg['rows'][base + 7]
        if ds[0xD91]:
            calls.append(('10B9',))

    def b52c(w):
        found = 1
        for k in range(1, SLOTS + 1):
            if u16(ds, (s8(frame[FL - 1]) * 0x21 + 3 * k + 0xD0E3) & 0xFFFF) == w & 0xFFFF:
                found = 0
        return found

    def c358(p):
        if p == 0:
            return
        r15 = (u16(ds, PTR['rows15']) + 15 * p) & 0xFFFF
        if reg['rows'][(u16(ds, PTR['rows']) + 8 * p + 1) & 0xFFFF] < 0x12:
            return
        n = ask('36B5', reg['table'][u16(ds, PTR['table']) + 4])
        if n & 0xFF:
            calls.append(('0702', MESSAGE))
            return
        if reg['rows15'][r15 + 0xC]:
            reg['rows15'][r15 + 0xD] = 0
        else:
            calls.append(('C0A3', p, 0, 0))

    def c4b3(first, second):
        ds[0xCD4] = first & 0xFF
        ds[0xDE8A] = ds[0xDE88]
        ds[0xDE88] = 2

    def e4ca(club_off, j):
        k = fw(frame, 6)
        reg['club'][(club_off + 2) & 0xFFFF] = (ds[SCORE[0]] + 16 * ds[SCORE[1]]) & 0xFF
        b = reg['lineup'][(u16(ds, PTR['lineup']) + (j * 0xAE & 0xFFFF) + 3 * k - 0xB0) & 0xFFFF]
        reg['club'][club_off] = b
        reg['club'][(club_off + 1) & 0xFFFF] = reg['teams'][(u16(ds, PTR['teams']) + b * 0x3E - 7) & 0xFFFF]

    def e532(w):
        if ds[0xD6DD] == 0:
            return
        a = s8(ds[SCORE[0]] - ds[SCORE[1]])
        cb = (u16(ds, PTR['club']) + 0x2E * w) & 0xFFFF
        x = reg['club'][(cb - 0x18) & 0xFFFF]
        if a > s8((x & 15) - (x >> 4)) and a > 0:
            e4ca((cb - 0x1A) & 0xFFFF, w)
            return
        x = reg['club'][(cb - 0x14) & 0xFFFF]
        if a < s8((x & 15) - (x >> 4)) and a < 0:
            e4ca((cb - 0x16) & 0xFFFF, w)

    def put(at, v):
        fill[at & 0xFFFF] = v & 0xFF
        fill[(at + 1) & 0xFFFF] = v >> 8 & 0xFF

    def c0020(x):
        base, attr = fw(frame, -0xA), fw(frame, 4)
        put(base + 2 * x - 2, attr + 0xDC)
        put(base + 2 * ((x + 0x50) & 0xFFFF) - 2, attr + 0xDB)

    def c0060(b, w):
        for i in range(1, 8):
            if ds[(LAYOUT_TABLE + 10 * i + (b & 0xFF)) & 0xFFFF]:
                t = u16(ds, FILL_TABLE + 2 * i)
                if i < 4:
                    at = fw(frame, -0xA) + 2 * ((w + t + 1) & 0xFFFF) - 2
                    for n in range(4):
                        put(at + 2 * n, fw(frame, 4) + 0xDF)
                else:
                    c0020((w + t) & 0xFFFF)

    def c0085():
        calls.append(('007C', 0x1C, ('ds', 0xD1D0)))

    def c0273(w8, w6):
        b = reg['lineup'][(u16(ds, PTR['lineup']) + (0xAE * w8 & 0xFFFF) + 3 * w6 - 0xB1) & 0xFFFF]
        w6 &= 0xFF
        if b == 6 and w6 in (0xC, 0x16):
            return 1
        return int(b in (7, 8) and w6 in (0xC, 0x16, 0x21, 0x2B, 0x35))

    value = None
    if name == 'A5BE':
        a5be()
    elif name == 'A613':
        a613(args[0])
    elif name == 'A741':
        a741()
    elif name == 'A7BB':
        a7bb()
    elif name == 'AC52':
        ac52(args[0])
    elif name == 'B52C':
        value = b52c(args[0])
    elif name == 'C358':
        c358(args[0])
    elif name == 'C4B3':
        c4b3(*args)
    elif name == 'E4CA':
        e4ca(args[0], fw(frame2, 6))
    elif name == 'E532':
        e532(args[0])
    elif name == '0060':
        c0060(*args)
    elif name == '0020':
        c0020(args[0])
    elif name == '1998:0085':
        c0085()
    elif name == '1998:0273':
        value = c0273(*args)
    else:
        raise KeyError(name)
    return value, calls, {'ds': ds, 'regions': reg, 'lst': lst, 'fill': fill, 'frame': frame, 'frame2': frame2}
