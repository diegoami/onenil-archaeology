"""T291: the rule of the scout's list routines `01EF:03BD`, `04A4`, `0572`, `0E7D` and `1B55:453D` (a model, checked against the routines' machine code).

A routine is `rule(name, args, st, script)`: `args` the words in the order pushed except the frame pointer (a far pointer as the pair (segment, offset)), `st` the state {'ds': the 64 KiB data segment, 'regions': {'teams',
'table', 'players', 'p8': the bytes the far pointers `DS:D7C2`, `D7D2`, `D7BE`, `D7BA` point at}, 'frame': the 64 bytes around the caller's frame pointer (the byte at `bp + k` is `frame[32 + k]`), 'ax': AX at the entry}`.
`232A:0085` is a stub. It returns (None, the calls made in order, the state after).
"""
TEAMS, TABLE, PLAYERS, P8 = 0xD7C2, 0xD7D2, 0xD7BE, 0xD7BA     # the far pointers in the data segment (the offset word; the segment is the word after it)
LIST, COUNT = 0xD1DA, 0xD686                    # the list of ids: the word i is at `D1DA + 2 i` (i from 1); the count
MANAGER_CLUB = 0xDCB9                           # the club of the manager m is the byte `DCB9 + m`
CLUB_IDS = 0xD7D5                               # the club of the place i is the byte `D7D5 + i`
FRAME = 32
REGION_OF = {0x4C00: 'teams', 0x5400: 'table'}      # the segment of each region (the oracle's)


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    frame = bytearray(st['frame'])
    calls = []

    def put(at, word):
        ds[at & 0xFFFF], ds[(at + 1) & 0xFFFF] = word & 0xFF, word >> 8

    def key(i):                                      # the byte +7 of the 8-byte record of the id at the place i
        return reg['p8'][(u16(ds, P8) + (u16(ds, LIST + 2 * i) << 3 & 0xFFFF) + 7) & 0xFFFF]

    def sort(lo, hi):
        i, j = lo, hi
        pivot = key(((lo + hi) & 0xFFFF) >> 1)
        rounds = set()
        while True:
            seen = set()
            while key(i) < pivot and i not in seen:           # a place that comes round again ends a scan (the routine's never does: a wrong reading must not loop)
                seen.add(i)
                i = i + 1 & 0xFFFF
            seen = set()
            while key(j) > pivot and j not in seen:
                seen.add(j)
                j = j - 1 & 0xFFFF
            if i <= j:
                a, b = u16(ds, LIST + 2 * i), u16(ds, LIST + 2 * j)
                put(LIST + 2 * i, b)
                put(LIST + 2 * j, a)
                i = i + 1 & 0xFFFF
                j = j - 1 & 0xFFFF
            if i > j or (i, j) in rounds:
                break
            rounds.add((i, j))
        if range(lo, j):                              # a non-empty range: lo < j (the routine's test; a range of one place is not sorted again)
            sort(lo, j)
        if range(i, hi):
            sort(i, hi)

    def append(w):                                   # `1B55:453D`
        if u16(ds, COUNT) < 0x190:
            put(COUNT, u16(ds, COUNT) + 1)
            put(LIST + 2 * u16(ds, COUNT), w)

    def offer(seg, off):                             # `04A4`
        club = ds[(MANAGER_CLUB + reg['table'][(u16(ds, TABLE) + 4) & 0xFFFF]) & 0xFFFF]
        for i in range(1, 21):
            w = u16(reg[REGION_OF[seg]], off + 2 * i - 2)
            if w == 0 or reg['p8'][(u16(ds, P8) + (w << 3 & 0xFFFF)) & 0xFFFF] == club or reg['p8'][(u16(ds, P8) + (w << 3 & 0xFFFF) + 1) & 0xFFFF] <= 0x11:
                continue
            at = u16(ds, PLAYERS) + (w * 15 & 0xFFFF)
            if reg['players'][(at + 0xD) & 0xFFFF] == 2 or reg['players'][(at + 0xC) & 0xFFFF] == 0:
                append(w)

    def build(kind):                                 # `0572`
        put(COUNT, 0)
        put(LIST + 2, 0)
        for i in range(1, 0xB1):
            club = ds[(CLUB_IDS + i) & 0xFFFF]
            level = reg['teams'][(u16(ds, TEAMS) + (club * 0x3E & 0xFFFF) - 7) & 0xFFFF]
            if int(1 <= level <= 5) == kind & 0xFF:
                offer(0x4C00, (u16(ds, TEAMS) + (club * 0x3E & 0xFFFF) + 0xFFC2) & 0xFFFF)
                if club == ds[MANAGER_CLUB + 1]:
                    offer(0x5400, (u16(ds, TABLE) + 0x58) & 0xFFFF)
                elif club == ds[MANAGER_CLUB + 2]:
                    offer(0x5400, (u16(ds, TABLE) + 0x80) & 0xFFFF)
        if range(1, u16(ds, COUNT)):
            sort(1, u16(ds, COUNT))

    if name == '03BD':
        sort(*args)
    elif name == '453D':
        append(args[0])
    elif name == '04A4':
        offer(*args[0])
    elif name == '0572':
        build(args[0])
    elif name == '0E7D':
        frame[FRAME - 2], frame[FRAME - 1] = 1, 0
        frame[FRAME - 5] = 1
        calls.append(('0085',))
        build(frame[FRAME - 6])
    else:
        raise KeyError(name)
    return None, calls, {'ds': ds, 'regions': reg, 'frame': frame}
