"""T476: the rules of `01EF:2AB4` (the human managers of the season end: the leaving screen or the manager's screen of each, by the level of his club), `01EF:2CD1` (the new-season head: the state record's
week count and season counter, the season's steps in order, the working byte +0x38 of every club of the list) and `01EF:2EFA` (the order of the staff list `DS:D1DA`: the staff of the clubs by the clubs'
rank, then the free entries of the group) (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` the words in the order pushed (`2AB4()`, `2CD1()`, `2EFA(unused)`); `st` {'ds': the 64 KiB data segment, 'regions': the regions the routine uses (oracle.ENTRIES),
'ss': the 64 KiB stack segment with the arguments pushed, 'ax' and 'dx': AX and DX at the entry}; `script` {the callee's name: the answers, in order}: an answer is the AX the callee leaves, or (AX, effects)
with the effects {'ds': {address: byte}, 'regions': {region: {offset: byte}}, 'fill': True (what `24BC:0222` does)}. A callee call is (its name, the words it reads in the order pushed); the real callee `2AB4`
of `2CD1` is listed as a call and its own calls follow. It returns (the value (AX, DX), the calls made in order, the state after). What the callees do is not modelled but the effects the script names.
"""
START = 0xFFF0
DS_SEG = 0x2864             # the data segment's paragraph (the first word `24BC:0222` is given)
CLUB62_AT = 0xD7C2          # DS:D7C2, the far pointer to the 62-byte club records (club 1 is at the pointer)
REC_AT = 0xD7D2             # DS:D7D2, the far pointer to the state record (byte 0: the week count, +1: the season counter, +3: the number of human managers)
STAFF_AT = 0xDCC8           # DS:DCC8, the far pointer to the 4-byte staff entries (byte 0: the club, 0 free)
SEGMENTS = {0x6000: 'club62', 0x7000: 'staff', 0x8000: 'rec'}
MANAGERS = 0xDCB9           # DS:DCB9 + k, the club of the human manager k (1 ...), 0 none
LIST = 0xD7D5               # DS:D7D5 + position, the club of a position of the club list (176 positions, the first is 1)
RANKS = 0xD4FB              # DS:D4FB + rank: the club of that rank (the table `2EFA` builds, 176 bytes from DS:D4FC)
FILL_AT = 0xD4FC
COUNT_AT = 0xD686           # the count of the list DS:D1DA
KIND_AT = 0x27F             # the kind of staff of the screen (byte); the words at DS:027E + 2 kind are the group's bases
BASES_AT = 0x27E
RANK, STAFF, LEVEL, WORK = 0x33, 0x28, 0x37, 0x38          # the club record's bytes: rank (F180), the word of the staff of kind 0 (+2 per kind), level, the working byte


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
        if 'fill' in effects:
            ds[words[1]:words[1] + words[2]] = bytes([words[3]]) * words[2]
        return answer

    def club_at(club):
        """The offset of the 62-byte record of `club` in its region (the first club is at the pointer), and the region."""
        clubs, base = region(CLUB62_AT)
        return clubs, (base + 62 * club - 62) & 0xFFFF

    def first():
        """Whether byte +1 of the state record is 1 (the routine reads it again at every test)."""
        states, at = region(REC_AT)
        return states[(at + 1) & 0xFFFF] == 1

    def managers(own_frame):
        """`2AB4`: for each human manager k = 1 ... byte +3 of the state record with a club, his club's level above 4 (signed) calls `291E(k)`, else `6F7F(k, 0)`."""
        states, at = region(REC_AT)
        count = states[(at + 3) & 0xFFFF]
        if own_frame:
            put(bp - 8, count)
        for k in range(1, count + 1):
            if own_frame:
                put(bp - 2, k)
            club = ds[(MANAGERS + k) & 0xFFFF]
            if club:
                clubs, at = club_at(club)
                if signed(clubs[(at + LEVEL) & 0xFFFF]) > 4:
                    stub('01EF:291E', k)
                else:
                    stub('1B55:6F7F', k, 0)
        return max(count, 1)

    ax, dx = st['ax'], st['dx']
    if name == '2AB4':
        ax = managers(True)
    elif name == '2CD1':
        states, at = region(REC_AT)
        states[at] = 0
        states[(at + 1) & 0xFFFF] = states[(at + 1) & 0xFFFF] + 1 & 0xFF
        stub('26C9:181A' if first() else '06E8:26C3')
        stub('06E8:0E75')
        if not first():
            stub('06E8:2B01')
        stub('1B55:4019')
        stub('01EF:2142')
        if not first():
            calls.append(('01EF:2AB4',))
            managers(False)
        stub('1B55:6284' if first() else '06E8:32E3')
        stub('06E8:0AD1', 8, 3)
        stub('06E8:0AD1', 0x17, 4)
        for position in range(1, 0xB1):
            clubs, at = club_at(ds[(LIST + position) & 0xFFFF])
            clubs[(at + WORK) & 0xFFFF] = 0xA
        put(bp - 2, position)
        stub('01EF:232F')
        if not first():
            stub('1B55:2A7C')
            stub('01EF:24E4')
        ax = stub('01EF:2B18')
    elif name == '2EFA':
        stub('232A:0085')
        ds[COUNT_AT] = ds[COUNT_AT + 1] = 0
        stub('24BC:0222', DS_SEG, FILL_AT, 0xB0, 0)
        for position in range(1, 0xB1):
            clubs, at = club_at(position)
            ds[(RANKS + clubs[(at + RANK) & 0xFFFF]) & 0xFFFF] = position
        dx = dx & 0xFF00 | position
        for position in range(1, 0xB1):
            clubs, at = club_at(ds[(RANKS + position) & 0xFFFF])
            put(bp - 6, at)
            at = at + 2 * signed(ds[KIND_AT]) + STAFF
            staff = clubs[at & 0xFFFF] | clubs[(at + 1) & 0xFFFF] << 8
            if staff:
                stub('1B55:453D', staff)
        put(bp - 2, position)
        base = word(BASES_AT + 2 * signed(ds[KIND_AT]))
        limit = base + 0xC8 & 0xFFFF
        put(bp - 4, limit)
        ax = base + 1 & 0xFFFF
        if not 0xFF38 <= base < 0xFFFF:          # the first entry is above the last (unsigned) for the bases 0xFF38 ... 0xFFFE, where the last wraps below it
            for entry in range(ax, limit + 1):
                staff, at = region(STAFF_AT)
                if staff[(at + (entry << 2)) & 0xFFFF] == 0:
                    stub('1B55:453D', entry)
            put(bp - 2, entry)
            ax = entry
    else:
        raise KeyError(name)
    return (ax, dx), calls, {'ds': ds, 'regions': regions, 'ss': ss}
