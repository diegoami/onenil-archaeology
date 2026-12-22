"""T472: the rules of `01EF:1EAA` (gives the clubs of a range of the club list their level and place and records the level moves in the caller's frame), `01EF:21F0` (the Hoare quicksort of the club
list by byte +0x34 of the club record, highest first; it calls itself) and `01EF:25BC` (the saturating add into byte +0x34 of a club record) (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` the words in the order pushed (`1EAA(first, last, level, frame)`, `21F0(low, high, frame)`, `25BC(club, value, frame)`); `st` {'ds': the 64 KiB data segment, 'regions': the
regions the routine uses (oracle.ENTRIES), 'ss': the 64 KiB stack segment with the arguments pushed, 'ax' and 'dx': AX and DX at the entry}; `script` {the callee's name: the answers, in order}: an answer is
the AX the callee leaves. A callee call is (its name, the words it reads in the order pushed); `21F0` calls itself, every call (the first included) is one. It returns (the value (AX, DX), the calls made in
order, the state after). What `1B55:1B8E` decides (the country test) is not modelled: the model checks the call and uses the answer.
"""
START = 0xFFF0
CLUB62_AT = 0xD7C2          # DS:D7C2, the far pointer to the 62-byte club records (club 1 is at the pointer)
REC_AT = 0xD7D2             # DS:D7D2, the far pointer to the state record (byte +1: the season counter)
SEGMENTS = {0x6000: 'club62', 0x8000: 'rec'}
TABLE = 0xD7D5              # DS:D7D5 + position, the club of a position of the club list (176 positions, the first is 1)
LEVEL, PLACE, SCORE = 0x37, 0x36, 0x34          # the club record's bytes: level, place in the division, the score the season end adds up


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    ss = bytearray(st['ss'])
    regions = {k: bytearray(v) for k, v in st['regions'].items()}
    queue = {k: list(v) for k, v in script.items()}
    calls = []
    bp = START - 2 * len(args) - 4          # the frame pointer of the routine (the call pushes the return address, `enter`/`push bp` the old bp)

    def word(at):
        return ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 8

    def put(at, value):
        ss[at & 0xFFFF] = value & 0xFF
        ss[(at + 1) & 0xFFFF] = value >> 8 & 0xFF

    def signed(v):
        return (v & 0xFF) - (0x100 if v & 0x80 else 0)

    def region(at):
        """The bytes of the region the far pointer at `at` holds, and its offset."""
        return regions[SEGMENTS[word(at + 2)]], word(at)

    def stub(callee, *words):
        """A callee: the words it reads are recorded; its answer comes from the script (0 when it has none)."""
        calls.append((callee, *words))
        return queue[callee].pop(0) if queue.get(callee) else 0

    def club_at(club):
        """The offset of the 62-byte record of `club` in its region (the first club is at the pointer), and the region."""
        clubs, base = region(CLUB62_AT)
        return clubs, (base + 62 * club - 62) & 0xFFFF

    ax, dx = st['ax'], st['dx']
    if name == '25BC':
        club, value = args[0], args[1]
        clubs, at = club_at(club)
        ax = 62 * club & 0xFFFF
        total = clubs[(at + SCORE) & 0xFFFF] + value & 0xFFFF
        if total > 0xFF:
            clubs[(at + SCORE) & 0xFFFF] = 0xFF
        else:
            dx = dx & 0xFF00 | value & 0xFF
            clubs[(at + SCORE) & 0xFFFF] = clubs[(at + SCORE) & 0xFFFF] + value & 0xFF
    elif name == '21F0':
        def key(position):
            clubs, at = club_at(ds[(TABLE + position) & 0xFFFF])
            return clubs[(at + SCORE) & 0xFFFF]

        def sort(low, high, frame, at):
            """One call: the locals at `at` (`bp`): i at -2, j at -4, the swap's word at -6, the pivot at -8. The deeper frames of the recursion (`at` None) are dead stack: not compared, so not written."""

            def local(offset, value):
                if at is not None:
                    put(at + offset, value)

            calls.append(('21F0', low, high, frame))
            i, j = low, high
            pivot = key((low + high & 0xFFFF) >> 1)
            while True:
                while key(i) > pivot:
                    i = i + 1 & 0xFFFF
                while key(j) < pivot:
                    j = j - 1 & 0xFFFF
                if i <= j:
                    swap = ds[(TABLE + i) & 0xFFFF]
                    local(-6, swap)
                    ds[(TABLE + i) & 0xFFFF] = ds[(TABLE + j) & 0xFFFF]
                    ds[(TABLE + j) & 0xFFFF] = swap
                    i = i + 1 & 0xFFFF
                    j = j - 1 & 0xFFFF
                if i > j:
                    break
            local(-2, i)
            local(-4, j)
            local(-8, pivot)
            if low < j:
                sort(low, j, frame, None)
            answer = i
            if i < high:
                answer = sort(i, high, frame, None)
            return answer

        ax = sort(args[0], args[1], args[2], bp)
    elif name == '1EAA':
        first, last, level, frame = args
        count = 1
        put(bp - 8, last)
        ax = first
        if first <= last:
            ax = last
            for position in range(first, last + 1):
                club = ds[(TABLE + position) & 0xFFFF]
                clubs, at = club_at(club)
                old = clubs[(at + LEVEL) & 0xFFFF]
                if level & 0xFF == 5 and stub('1B8E', club) & 0xFF == 0:
                    clubs[(at + LEVEL) & 0xFFFF] = 6
                else:
                    clubs[(at + LEVEL) & 0xFFFF] = level & 0xFF
                new = clubs[(at + LEVEL) & 0xFFFF]
                clubs[(at + PLACE) & 0xFFFF] = 0 if signed(new) >= 5 else count & 0xFF
                count = count + 1 & 0xFFFF
                states, base = region(REC_AT)
                if states[(base + 1) & 0xFFFF] != 1:
                    if signed(old) > signed(new):
                        counter = frame + signed(new) - 0x5C
                        ss[counter & 0xFFFF] = ss[counter & 0xFFFF] + 1 & 0xFF
                        dx = ss[counter & 0xFFFF]
                        ss[(frame + 6 * signed(new) + dx - 0x2B) & 0xFFFF] = club
                    elif signed(old) < signed(new):
                        counter = frame + signed(old) - 0x64
                        ss[counter & 0xFFFF] = ss[counter & 0xFFFF] + 1 & 0xFF
                        dx = ss[counter & 0xFFFF]
                        ss[(frame + 6 * signed(old) + dx - 0x55) & 0xFFFF] = club
            put(bp - 2, position)
            ss[(bp - 5) & 0xFFFF] = old
            put(bp - 0xC, at)
            put(bp - 0xA, word(CLUB62_AT + 2))
        put(bp - 4, count)
    else:
        raise KeyError(name)
    return (ax, dx), calls, {'ds': ds, 'regions': regions, 'ss': ss}
