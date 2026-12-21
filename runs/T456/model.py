"""T456: the rules of `06E8:2BA1` (the buyer search: one candidate club), `1B55:535B` (the rating byte of a new player), `1B55:5C2F` (the three bytes `p15[6..8]` of a new player),
`1B55:5E5C` (the name class) and `1B55:6170` (the refill of a slot) (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` the words in the order pushed (`2BA1(pid)`, `535B(id)`, `5C2F(id)`, `5E5C()`, `6170(club, slot, position)`); `st` {'ds': the 64 KiB data segment, 'regions': the regions the
routine uses (oracle.ENTRIES), 'ax'}; `script` {the callee's name: the AX it answers, in order}: a draw of the generator `232A:076D` is a callee whose answer is the draw. A callee call is (its name, the
words it reads in the order pushed). It returns (the value in AX or None, the calls made in order, the state after).
What the callees do (the generator, the id search, the clearing of the records, 5284, 6557, 53FB, the place count) is not modelled: the model checks the order and the arguments of their calls, the data
read, the bytes written and the answers used.
"""
DS_SEG = 0x2864
SS_SEG = 0x9000
START = 0xFFF0
P8_AT = 0xD7BA              # DS:D7BA, the far pointer to the 8-byte player records
P15_AT = 0xD7BE             # DS:D7BE, the far pointer to the 15-byte player records
CLUB_AT = 0xD7C2            # DS:D7C2, the far pointer to the club records (0x3E bytes a club; club 1 is at the pointer)
PLIST_AT = 0xD7AA           # DS:D7AA, the far pointer to the name class bytes
CNTY_AT = 0xD7B6            # DS:D7B6, the far pointer to the club country bytes (club 1 is at the pointer)
NAT_AT = 0xD7AE             # DS:D7AE, the far pointer to the player nationality bytes
SEGMENTS = {0x4000: 'p8', 0x5000: 'p15', 0x6000: 'club', 0x7000: 'plist', 0x8000: 'geo'}
CAPACITY = 0xA262           # DS:A262 + level, the capacity of a club of that level
FORMATION = 0xD885          # DS:D885 + club, the club's formation row
ROWS = 0x9404               # DS:9404 + 14 * row, the thirteen positions of a formation (14 bytes a row)
CLASSES = 0x12E2            # DS:12E2, the number of name classes, then the classes
RATING_BASE = 0x12CE        # DS:12CE + kp, the base of the rating byte
AGE_BASE = 0x1312           # DS:1312 + kp, the base of the age


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    regions = {k: bytearray(v) for k, v in st['regions'].items()}
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def word(at):
        return ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 8

    def call(stub, *words):
        """A callee: the words it reads are recorded."""
        calls.append((stub, *words))

    def ask(stub, *words):
        """A callee whose answer the routine uses: the next scripted AX (the script must hold it, as a word)."""
        call(stub, *words)
        return queue[stub].pop(0)

    def region(at):
        """The bytes of the region the far pointer at `at` holds, and its offset."""
        return regions[SEGMENTS[word(at + 2)]], word(at)

    value = None
    if name == '2BA1':
        players, offset = region(P8_AT)
        mine = offset + 8 * args[0]

        def player(k):
            return players[(mine + k) & 0xFFFF]

        def search():
            c = ask('076D', 0xB0)
            if player(0) == c:
                return 0
            if ask('0E7A', c) & 0xFF:
                return 0
            clubs, base = region(CLUB_AT)
            rec = base + 0x3E * c - 0x3E
            level = clubs[(rec + 0x37) & 0xFFFF]
            if ds[(CAPACITY + level - 0x100 * (level > 0x7F)) & 0xFFFF] < clubs[(rec + 0x32) & 0xFFFF]:
                return 0
            if abs(0xB1 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x50) >= 12:
                return 0
            row = ROWS + 14 * ds[(FORMATION + c) & 0xFFFF]
            geo, home = region(CNTY_AT)
            nationality, born = region(NAT_AT)
            stale = c & 0xFF00
            country = geo[(home + c - 1) & 0xFFFF]
            if geo[(home + player(0) - 1) & 0xFFFF] != country and nationality[(born + args[0]) & 0xFFFF] != country:
                answer = ask('0D1C', 10)
                if not answer & 0xFF:
                    return 0
                stale = answer & 0xFF00
            buffer = START - 6 - 0x110
            call('0C6F', SS_SEG, buffer, stale | player(7))
            if not ask('0BFE', SS_SEG, buffer, DS_SEG, row):
                return 0
            if not ask('2B23', c, player(7)) & 0xFF:
                return 0
            return c

        value = search()
    elif name == '5E5C':
        count = ds[CLASSES]
        draw = ask('076D', count)
        value = draw & 0xFF00 | ds[(CLASSES + draw) & 0xFFFF]
    elif name == '5C2F':
        extra, offset = region(P15_AT)
        at = offset + 15 * args[0]
        extra[(at + 6) & 0xFFFF] = ask('076D', 0x20) & 0xFF
        extra[(at + 7) & 0xFFFF] = (ask('076D', 0x10) + 8) & 0xFF
        extra[(at + 8) & 0xFFFF] = extra[(at + 7) & 0xFFFF]
    elif name == '535B':
        players, offset = region(P8_AT)
        at = offset + 8 * args[0]
        raised = ask('076D', 3)
        lowered = ask('076D', 3)
        base = ds[RATING_BASE + (players[(at + 7) & 0xFFFF] == 0)]
        players[(at + 2) & 0xFFFF] = (base + lowered - raised) & 0xFF
        players[(at + 2) & 0xFFFF] = max(players[(at + 2) & 0xFFFF], players[(at + 1) & 0xFFFF] - 6)
    elif name == '6170':
        club, slot, position = args
        identity = ask('5B7E', club)
        classes, offset = region(PLIST_AT)
        classes[(offset + identity) & 0xFFFF] = ask('5E5C') & 0xFF
        players, offset = region(P8_AT)
        mine = offset + 8 * identity
        call('0222', word(P8_AT + 2), mine & 0xFFFF, 8, 0)
        call('0222', word(P15_AT + 2), (word(P15_AT) + 15 * identity) & 0xFFFF, 0xF, 0)
        clubs, base = region(CLUB_AT)
        at = base + 0x3E * club - 0x3E + 2 * slot - 2
        clubs[at & 0xFFFF] = identity & 0xFF
        clubs[(at + 1) & 0xFFFF] = identity >> 8 & 0xFF
        players[mine & 0xFFFF] = club & 0xFF
        players[(mine + 7) & 0xFFFF] = position & 0xFF
        players[(mine + 6) & 0xFFFF] = position & 0xFF
        players[(mine + 5) & 0xFFFF] = ask('076D', 0x10) & 0xFF
        older = ask('076D', 3)
        younger = ask('076D', 2)
        players[(mine + 1) & 0xFFFF] = (ds[AGE_BASE + (position & 0xFF == 0)] + younger - older) & 0xFF
        call('535B', identity)
        players[(mine + 3) & 0xFFFF] = (0xB0 - clubs[(base + 0x3E * club - 0xB) & 0xFFFF] + 0x50) & 0xFF
        call('5284', identity)
        call('5C2F', identity)
        call('6557', identity)
        call('53FB', identity)
    else:
        raise KeyError(name)
    return value, calls, {'ds': ds, 'regions': {k: bytes(v) for k, v in regions.items()}}
