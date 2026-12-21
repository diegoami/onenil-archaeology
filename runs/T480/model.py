"""T480: the rules of `01EF:4227` (the quicksort of the league order, on the points byte, descending), `01EF:4305` (the pass over adjacent slots that orders equal-points clubs by the signed low byte of the goal
difference, then by the goals for), `01EF:4450` (the league order of the five groups of 16: the quicksort and the pass on each, then the places 1 ... 16 written into the club records) and `01EF:4ACD` (the weekly
cup handler: the dispatch on the class byte of the week `DS:A26A`) (a model, checked against the routines' machine code; `24BC:0203`, the swap of two index slots, runs for real inside `4305`).

`rule(name, args, st, script)`: `args` the words in the order pushed (`4227(lo, hi, link)`, `4305(lo, hi, link)`, `4450()`, `4ACD(unused)`); `st` {'ds': the 64 KiB data segment, 'regions': the regions the routine uses
(oracle.ENTRIES), 'ss': the 64 KiB stack segment with the arguments pushed, 'ax' and 'dx': AX and DX at the entry}; `script` {the callee's name: the answers, in order}: an answer is the AX the callee leaves, or
(AX, effects) with the effects {'ds': {address: byte}, 'regions': {region: {offset: byte}}}. A call is (its name, the words it reads in the order pushed); the real callees (`4227`, `4305`, `24BC:0203`) are listed as
calls and their own calls follow. It returns (the value (AX, DX), the calls made in order, the state after). What the stubs do is not modelled but the effects the script names.
"""
START = 0xFFF0
DS_SEG = 0x2864             # the data segment's paragraph (the first word `24BC:0203` is given)
CLUB62_AT = 0xD7C2          # DS:D7C2, the far pointer to the 62-byte club records (club 1 is at the pointer)
ROWS_AT = 0xD7C6            # DS:D7C6, the far pointer to the 12-byte rows of the league table (club 1 is at the pointer)
REC_AT = 0xD7D2             # DS:D7D2, the far pointer to the state record (byte 0: the week, +3: the number of human managers, +4: the manager shown)
SEGMENTS = {0x6000: 'club62', 0x5000: 'rows12', 0x8000: 'rec'}
INDEX = 0xD7D5              # DS:D7D5 + position, the club of a position of the order (the first position is 1; 16 a division)
MANAGERS = 0xDCB9           # DS:DCB9 + k, the club of the human manager k (1 ...), 0 none
CLASS_AT = 0xA26A           # DS:A26A + week, the class of the week
POINTS, GOALS_FOR, GOALS_AGAINST = 1, 8, 10          # the 12-byte row's byte and words
PLACE, LEVEL = 0x36, 0x37                            # the club record's bytes: the place in its division, the level


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    ss = bytearray(st['ss'])
    regions = {k: bytearray(v) for k, v in st['regions'].items()}
    queue = {k: list(v) for k, v in script.items()}
    calls = []
    bp = START - 2 * len(args) - 4          # the frame pointer of the routine (the call pushes the return address, `enter` the old bp)

    def word(at):
        return ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 8

    def put(at, value):
        ss[at & 0xFFFF] = value & 0xFF
        ss[(at + 1) & 0xFFFF] = value >> 8 & 0xFF

    def signed(v):
        return (v & 0xFF) - ((v & 0x80) << 1)

    def region(at):
        """The bytes of the region the far pointer at `at` holds, and its offset."""
        return regions[SEGMENTS[word(at + 2)]], word(at)

    def stub(callee, *words):
        """A callee: the words it reads are recorded, the effects its script names are done; its answer comes from the script (0 when it has none)."""
        calls.append((callee, *words))
        answer = queue[callee].pop(0) if queue.get(callee) else 0
        effects = {}
        if isinstance(answer, tuple):
            answer, effects = answer
        for a, v in effects.get('ds', {}).items():
            ds[a] = v
        for key, changes in effects.get('regions', {}).items():
            for a, v in changes.items():
                regions[key][a] = v
        return answer & 0xFFFF

    def club_at(club):
        """The offset of the 62-byte record of `club` in its region (the first club is at the pointer), and the region."""
        clubs, base = region(CLUB62_AT)
        return clubs, (base + 62 * club - 62) & 0xFFFF

    def row_at(club):
        """The offset of the 12-byte row of `club` in its region (the first club is at the pointer), and the region."""
        rows, base = region(ROWS_AT)
        return rows, (base + 12 * club - 12) & 0xFFFF

    def club_of(position):
        return ds[(INDEX + position) & 0xFFFF]

    def points(position):
        rows, at = row_at(club_of(position))
        return rows[(at + POINTS) & 0xFFFF]

    def cell(table, at):
        return table[at & 0xFFFF] | table[at + 1 & 0xFFFF] << 8

    def quicksort(lo, hi, link):
        """`4227(lo, hi, link)`: the Hoare quicksort of the positions lo ... hi by the points, descending; the pivot is the middle position; every position is a word (16 bits); returns AX and the frame."""
        calls.append(('01EF:4227', lo, hi, link))
        i, j, mid = lo, hi, (lo + hi & 0xFFFF) >> 1
        pivot, held = points(mid), None
        while True:
            while points(i) > pivot:
                i = i + 1 & 0xFFFF
            while points(j) < pivot:
                j = j - 1 & 0xFFFF
            if i <= j:
                held = club_of(i)
                ds[INDEX + i & 0xFFFF] = club_of(j)
                ds[INDEX + j & 0xFFFF] = held
                i, j = i + 1 & 0xFFFF, j - 1 & 0xFFFF
            if i > j:
                break
        if lo < j:
            quicksort(lo, j, link)
        ax = i
        if i < hi:
            ax = quicksort(i, hi, link)[0]
        return ax, i, j, held, pivot

    def pass_(lo, hi, link, dx):
        """`4305(lo, hi, link)`: for i = lo + 1 ... hi, for j = hi down to i: the clubs at j - 1 and j swap (`24BC:0203(slot j, slot j - 1, 1)`) when their points are equal and the club at j has the greater signed low
        byte of F - A, or the same and the greater goals for (unsigned 16 bits). Returns AX, DX and the frame."""
        calls.append(('01EF:4305', lo, hi, link))
        first = lo + 1 & 0xFFFF
        if first > hi:
            return first, dx, {-6: hi}
        prev = None
        for i in range(first, hi + 1):
            for j in range(hi, i - 1, -1):
                rows, here = row_at(club_of(j))
                rows, prev = row_at(club_of(j - 1))
                if rows[here + POINTS & 0xFFFF] == rows[prev + POINTS & 0xFFFF]:
                    here_gf, prev_gf = cell(rows, here + GOALS_FOR), cell(rows, prev + GOALS_FOR)
                    here_gd = here_gf - cell(rows, here + GOALS_AGAINST) & 0xFF
                    dx = cell(rows, here + GOALS_AGAINST) & 0xFF00 | here_gd
                    prev_gd = prev_gf - cell(rows, prev + GOALS_AGAINST) & 0xFF
                    if signed(prev_gd) < signed(here_gd) or prev_gd == here_gd and here_gf > prev_gf:
                        calls.append(('24BC:0203', DS_SEG, j + INDEX & 0xFFFF, DS_SEG, j - 1 + INDEX & 0xFFFF, 1))
                        a, b = j + INDEX & 0xFFFF, j - 1 + INDEX & 0xFFFF
                        ds[a], ds[b] = ds[b], ds[a]
        return hi, dx, {-2: hi, -4: hi, -6: hi, -8: hi, -0xC: prev, -0xA: word(ROWS_AT + 2)}

    ax, dx = st['ax'], st['dx']
    if name == '4227':
        lo, hi, link = args
        ax, i, j, held, pivot = quicksort(lo, hi, link)
        for at, v in ((-2, i), (-4, j), (-8, pivot)):
            put(bp + at, v)
        if held is not None:
            put(bp - 6, held)
    elif name == '4305':
        ax, dx, frame = pass_(*args, dx)
        for at, v in frame.items():
            put(bp + at, v)
    elif name == '4450':
        for group in range(1, 6):
            base = 16 * group - 15
            quicksort(base, base + 15, bp)
            dx = pass_(base, base + 15, bp, dx)[1]
            for place, position in enumerate(range(base, base + 16), 1):
                clubs, at = club_at(club_of(position))
                clubs[at + PLACE & 0xFFFF] = place
        for at, v in ((-2, 80), (-4, 5), (-6, 81), (-8, 16), (-0xA, 80)):
            put(bp + at, v)
        ax = 80
    elif name == '4ACD':
        rec, at = region(REC_AT)
        put(bp - 8, at)
        put(bp - 6, word(REC_AT + 2))

        def week():
            return rec[at]

        def kind():
            return ds[CLASS_AT + week() & 0xFFFF]

        if kind() == 0:
            stub('01EF:4450')
            count = rec[at + 3 & 0xFFFF]
            put(bp - 0xA, count)
            for k in range(1, count + 1):
                put(bp - 4, k)
                if ds[MANAGERS + k & 0xFFFF]:
                    rec[at + 4 & 0xFFFF] = k
                    shown = True
                    if k != 1:
                        clubs, second = club_at(ds[0xDCBB])
                        clubs, first = club_at(ds[0xDCBA])
                        dx = dx & 0xFF00 | clubs[second + LEVEL & 0xFFFF]
                        shown = clubs[first + LEVEL & 0xFFFF] != dx & 0xFF
                    if shown:
                        stub('01EF:3EE3', week(), 1)
                        stub('01EF:4743', 0)
        elif stub('1B55:1798', week()) & 0xFF:
            stub('01EF:41EC')
        ax = week()
        kind_now = kind()
        if kind_now in (3, 4):
            if week() < (0x0E if kind_now == 3 else 0x1D):
                ax = stub('06E8:15E2', week(), kind_now, 1)
            else:
                ax = stub('06E8:1B31', kind_now, 1)
        elif kind_now == 5:
            if week() < 0x14:
                for b in range(6, 9):
                    ax = stub('06E8:1615', ax & 0xFF00 | b, 1)
                put(bp - 1, 8)
            elif week() == 0x39:
                ax = stub('06E8:1B31', 6, 1)
            else:
                for b in range(6, 9):
                    put(bp - 1, b)
                    if b != 7 or week() <= 0x30:
                        ax = stub('06E8:1B31', ax & 0xFF00 | b, 1)
                        if b == 6:
                            ax = stub('1B55:1798', week())
                            if ax & 0xFF:
                                ax = stub('01EF:487C', 1)
    else:
        raise KeyError(name)
    return (ax, dx), calls, {'ds': ds, 'regions': regions, 'ss': ss}
