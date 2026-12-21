"""T484: the rules of `06E8:01DF` (the cost per game of one staff entry), `06E8:021A` (the sum of the four staff of the manager's club: the weekly staff salaries), `06E8:2B23` (does the club have room
for another player of a position), `06E8:2D45` (does the club need a goalkeeper) and `06E8:3B6B` (the young player's contract screen: the key loop around the stubbed screen routines) (a model,
checked against the routines' machine code).

`rule(name, args, st, script)`: `args` the words in the order pushed (`021A()`, `01DF(id)`, `2B23(club, position)`, `2D45(club)`, `3B6B(player)`); `st` {'ds': the 64 KiB data segment, 'regions': the regions
the routine uses (oracle.ENTRIES), 'ss': the 64 KiB stack segment with the arguments pushed, 'ax' and 'dx': AX and DX at the entry}; `script` {the callee's name: the answers, in order}: an answer is the AX the
callee leaves, or (AX, effects) with the effects {'ds': {address: byte}, 'regions': {region: {offset: byte}}, 'dx': DX, 'poke': the byte `0EC4` steps through its far pointer}. A callee call is (its name,
the words it reads in the order pushed); the real callee `01DF` of `021A` is listed as a call and runs by the rule `cost`. It returns (the value (AX, DX), the calls made in order, the state after). What the
callees do is not modelled but the effects the script names.
"""
START = 0xFFF0
DS_SEG = 0x2864             # the data segment's paragraph (pushed as the segment of the strings `3B6B` hands its callees)
SS_SEG = 0x9000             # the stack segment's paragraph (`push ss`)
CS_SEG = 0x06E8             # the code segment (`push cs`: the callback `3B60`)
CLUB62_AT = 0xD7C2          # DS:D7C2, the far pointer to the 62-byte club records (club 1 is at the pointer)
REC_AT = 0xD7D2             # DS:D7D2, the far pointer to the state record (byte +4: the manager shown)
STAFF_AT = 0xDCC8           # DS:DCC8, the far pointer to the 4-byte staff entries (byte +2 the multiplier, byte +3 the role)
ROWS8_AT = 0xD7BA           # DS:D7BA, the far pointer to the 8-byte player rows (player 0 at the pointer)
ROWS15_AT = 0xD7BE          # DS:D7BE, the far pointer to the 15-byte contract rows of the players (player 0 at the pointer)
SEGMENTS = {0x4000: 'rows15', 0x5000: 'rows8', 0x6000: 'club62', 0x7000: 'staff', 0x8000: 'rec'}
MANAGERS = 0xDCB9           # DS:DCB9 + k, the club of the human manager k (1 ...), 0 none
ROLES = 0x2DC               # DS:02DC + role byte (signed): the role table `01DF` multiplies
QUOTA = 0x362               # DS:0362 + position: the most players of a position (F190 item 7)
KEEPERS = 0x370             # DS:0370 + level: the goalkeepers a club of that level keeps (F189 item 3)
KEY = 0xDE88                # DS:DE88: the key the screen loop reads
FLAG = 0x9A2A               # DS:9A2A: the byte the key 0xD toggles
STAFF, SIZE, LEVEL = 0x28, 0x32, 0x37          # the club record's bytes: the staff words (+2 per kind), the squad size, the level


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    ss = bytearray(st['ss'])
    regions = {k: bytearray(v) for k, v in st['regions'].items()}
    queue = {k: list(v) for k, v in script.items()}
    calls = []
    far = name in ('01DF', '3B6B')
    bp = START - 2 * len(args) - (4 if far else 2) - 2          # the frame pointer of the routine (the call pushes the return address, `enter` the old bp)
    ax, dx = st['ax'], st['dx']

    def word(at):
        return ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 8

    def put(at, value):
        ss[at & 0xFFFF] = value & 0xFF
        ss[(at + 1) & 0xFFFF] = value >> 8 & 0xFF

    def putb(at, value):
        ss[at & 0xFFFF] = value & 0xFF

    def arg(k):
        """The word the routine is pushed, counted from the last (k = 0) up."""
        return ss[bp + 4 + 2 * (k + (1 if far else 0))] | ss[bp + 5 + 2 * (k + (1 if far else 0))] << 8

    def signed(v):
        return (v & 0xFF) - ((v & 0x80) << 1)

    def region(at):
        """The bytes of the region the far pointer at `at` holds, and its offset."""
        return regions[SEGMENTS[word(at + 2)]], word(at)

    def stub(callee, *words):
        """A callee: the words it reads are recorded, the effects its script names are done; its answer (AX) comes from the script (0 when it has none)."""
        nonlocal ax, dx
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
        if 'dx' in effects:
            dx = effects['dx']
        if 'poke' in effects:
            ss[words[1] & 0xFFFF] = effects['poke']
        ax = answer

    def club_at(club):
        """The offset of the 62-byte record of `club` in its region (the first club is at the pointer), and the region."""
        clubs, base = region(CLUB62_AT)
        return clubs, (base + 62 * club - 62) & 0xFFFF

    def record(slot, at, clubs):
        """The word of slot k (1 ...) of the record at `at`."""
        return clubs[(at + 2 * slot - 2) & 0xFFFF] | clubs[(at + 2 * slot - 1) & 0xFFFF] << 8

    def row8(player):
        rows, base = region(ROWS8_AT)
        return rows, (base + (player << 3)) & 0xFFFF

    def cost(staff_id, own_frame):
        """`01DF(id)`: the role table byte of the entry's role byte (signed) times its multiplier byte."""
        staff, base = region(STAFF_AT)
        at = (base + (staff_id << 2)) & 0xFFFF
        multiplier = staff[(at + 2) & 0xFFFF]
        product = ds[(signed(staff[(at + 3) & 0xFFFF]) + ROLES) & 0xFFFF] * multiplier
        if own_frame:
            put(bp - 6, multiplier)
            put(bp - 4, product)
            put(bp - 2, 0)
        return product

    if name == '01DF':
        ax, dx = cost(arg(0), True), 0
    elif name == '021A':
        rec, at = region(REC_AT)
        put(bp - 0xA, at)
        put(bp - 8, word(REC_AT + 2))
        total = 0
        put(bp - 4, 0)
        for kind in range(1, 5):
            putb(bp - 5, kind)
            club = ds[(MANAGERS + rec[(at + 4) & 0xFFFF]) & 0xFFFF]
            clubs, base = club_at(club)
            calls.append(('06E8:01DF', clubs[(base + 2 * kind + STAFF) & 0xFFFF] | clubs[(base + 2 * kind + STAFF + 1) & 0xFFFF] << 8))
            ax = cost(calls[-1][1], False)
            total = total + ax & 0xFFFF
            put(bp - 4, total)
        put(bp - 2, total)
        ax, dx = total, 0
    elif name == '2B23':
        clubs, base = region(CLUB62_AT)
        base = (base + 62 * arg(1) - 62) & 0xFFFF
        put(bp - 0xA, base)
        put(bp - 8, word(CLUB62_AT + 2))
        count = 0
        put(bp - 6, 0)
        size = clubs[(base + SIZE) & 0xFFFF]
        put(bp - 0xC, size)
        for slot in range(1, size + 1):
            put(bp - 4, slot)
            rows, at = row8(record(slot, base, clubs))
            if rows[(at + 7) & 0xFFFF] == arg(0):
                count += 1
                put(bp - 6, count)
        putb(bp - 1, int(ds[(arg(0) + QUOTA) & 0xFFFF] > count))
        ax = int(ds[(arg(0) + QUOTA) & 0xFFFF] > count)
    elif name == '2D45':
        clubs, base = club_at(arg(0))
        put(bp - 0xA, base)
        put(bp - 8, word(CLUB62_AT + 2))
        count = 0
        put(bp - 6, 0)
        for slot in range(1, 0x15):
            put(bp - 4, slot)
            player = record(slot, base, clubs)
            if player:
                rows, at = row8(player)
                if rows[(at + 7) & 0xFFFF] == 0:
                    count += 1
                    put(bp - 6, count)
        ax = int(ds[(signed(clubs[(base + LEVEL) & 0xFFFF]) + KEEPERS) & 0xFFFF] > count)
        putb(bp - 1, ax)
    elif name == '3B6B':
        player = arg(0)
        rows, at8 = row8(player)
        put(bp - 8, at8)
        put(bp - 6, word(ROWS8_AT + 2))
        rows15, base15 = region(ROWS15_AT)
        base15 = (base15 + 15 * player) & 0xFFFF
        put(bp - 0xC, base15)
        put(bp - 0xA, word(ROWS15_AT + 2))
        putb(bp - 1, 0)
        rows15[(base15 + 0xD) & 0xFFFF] = 1
        rows15[(base15 + 9) & 0xFFFF] = rows[(at8 + 4) & 0xFFFF]
        stub('1B55:49D7', player)
        putb(bp - 3, ax)
        rows15[(base15 + 9) & 0xFFFF] = 0x14
        putb(bp - 2, rows[(at8 + 4) & 0xFFFF])
        stub('232A:052F', DS_SEG, 0x145E, DS_SEG, 0xDD5C)
        while True:
            stub('0AB9:95B3', player)
            stub('232A:052F', DS_SEG, 0x2FA4, DS_SEG, 0xDD5C)
            rows, at8 = row8(player)
            stub('1B55:724A', player, rows[(at8 + 6) & 0xFFFF])
            first = ax
            stub('1B55:44DC', player)
            stub('232A:041B', first, SS_SEG, bp - 0x10C, 6, 0x3B, DS_SEG, 0xDD5C)
            stub('1B55:483C', ss[(bp - 2) & 0xFFFF])
            stub('232A:07C9', dx, ax)
            stub('232A:041B', 0xE, SS_SEG, bp - 0x10C, 9, 0x3B, DS_SEG, 0xDD5C)
            stub('26C9:0A12', word(0xDD5C + 2), word(0xDD5C), word(0xDD58 + 2), word(0xDD58), 0xFA0)
            stub('232A:099B')
            if ds[KEY] == 1:
                ax = ax & 0xFF00 | ss[(bp - 1) & 0xFFFF]
                break
            if ds[KEY] == 5:
                ds[KEY] = 6
            elif ds[KEY] == 6:
                ds[KEY] = 5
            elif ds[KEY] == 0xD:
                ds[FLAG] = int(ds[FLAG] == 0)
                ax = ax & 0xFF00 | ds[FLAG]
            stub('232A:0EC4', SS_SEG, bp - 2, 0xFF, ds[KEY], ds[FLAG])
            if ds[KEY] == 2:
                ax = ax & 0xFF00 | int(ss[(bp - 2) & 0xFFFF] < ss[(bp - 3) & 0xFFFF])
                stub('232A:0098', ax, CS_SEG, 0x3B60)
                if ax & 0xFF == 0:
                    stub('232A:052F', DS_SEG, 0x30BE, DS_SEG, 0xDD58)
                    stub('232A:052F', DS_SEG, 0x4EDA, DS_SEG, 0xDD58)
                    stub('232A:099B')
                    rows15[(base15 + 9) & 0xFFFF] = ss[(bp - 2) & 0xFFFF]
                    putb(bp - 1, 1)
                    ax = ax & 0xFF00 | 1
                    break
    else:
        raise KeyError(name)
    return (ax, dx), calls, {'ds': ds, 'regions': regions, 'ss': ss}
