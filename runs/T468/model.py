"""T468: the rules of `01EF:198E` (the helper that stores a category's holder and value into the caller's frame), `01EF:19B7` (the team-statistics panel), `01EF:1C5B` (the top-scorers panel) and
`01EF:1D7A` (the statistics screen's entry with its gate) (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` the words in the order pushed (`198E(idx, kind, value, frame)`, `19B7(frame)`, `1C5B(division, frame)`, `1D7A()`); `st` {'ds': the 64 KiB data segment, 'regions': the
regions the routine uses (oracle.ENTRIES), 'ss': the 64 KiB stack segment with the arguments pushed, 'ax': AX at the entry}; `script` {the callee's name: the answers, in order}: an answer is the AX the callee
leaves, or (AX, effects) with the bytes the callee changes ({'ds': {offset: byte}, 'ptr': a byte stored through the far pointer the call was given first}). A callee call is (its name, the words it reads in
the order pushed). It returns (the value (AX, DX) of `198E` or None, the calls made in order, the state after).
What the callees do (the draws of text and numbers, the keyboard, the sort of the top scorers) is not modelled: the model checks the order and the arguments of their calls, the data read, the bytes written
and the answers used. The fill `24BC:0222` runs for real in the machine code and is modelled by its effect (`count` bytes of the low byte of `value`); `198E` runs for real inside `19B7` and is the same rule.
"""
DS_SEG = 0x2864
SS_SEG = 0x9000
CS_SEG = 0x01EF
START = 0xFFF0
P8_AT = 0xD7BA              # DS:D7BA, the far pointer to the 8-byte player records
P15_AT = 0xD7BE             # DS:D7BE, the far pointer to the 15-byte player records
CLUB62_AT = 0xD7C2          # DS:D7C2, the far pointer to the 62-byte club records (club 1 is at the pointer)
CLUB12_AT = 0xD7C6          # DS:D7C6, the far pointer to the 12-byte league records (club 1 is at the pointer)
REC_AT = 0xD7D2             # DS:D7D2, the far pointer to the state record
SEGMENTS = {0x4000: 'p8', 0x5000: 'p15', 0x6000: 'club62', 0x7000: 'club12', 0x8000: 'rec'}
FAR = ('1D7A',)             # the far entries
TABLE = 0xD7D5              # DS:D7D5 + row, the club of a roster slot (16 slots a division, the first slot is 1)
SCREEN = 0xDD5C             # DS:DD5C, the screen buffer's far pointer (pushed by its address with DS)
IDS = 0xD5AA                # DS:D5AA + 40 * division + 2 * row, the top scorers' player ids
KIND = 0x8708               # DS:8708 + the position byte of a player (the first character of its line)
KIND2 = 0x8716              # DS:8716 + the position byte of a player (the second)
GATE = 0xDE88               # DS:DE88, the screen's command byte (1 leaves)
DIVISION = 0xDCB9           # DS:DCB9 + record byte 4: the club whose division the screen opens on (0 none)
LETTER = 0xA23C             # DS:A23C + division - 1
TITLE = 0xDCE6              # DS:DCE6 + 16 * (division - 1)
CATEGORIES = [      # (the kind, the offset of the field in the league record, its width in bytes, whether a larger value takes the holder): the eight categories of the panel
    (1, 8, 2, True), (2, 8, 2, False), (3, 0xA, 2, False), (4, 0xA, 2, True), (5, 2, 1, True), (6, 6, 1, True), (7, 3, 1, True), (8, 7, 1, True),
]


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    ss = bytearray(st['ss'])
    regions = {k: bytearray(v) for k, v in st['regions'].items()}
    queue = {k: list(v) for k, v in script.items()}
    calls = []
    bp = START - 2 * len(args) - (4 if name in FAR else 2) - 2          # the frame pointer of the routine (the call pushes the return address, `enter` the old bp)

    def word(at):
        return ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 8

    def sbyte(at):
        return ss[at & 0xFFFF]

    def sword(at):
        return ss[at & 0xFFFF] | ss[(at + 1) & 0xFFFF] << 8

    def put(at, value):
        ss[at & 0xFFFF] = value & 0xFF
        ss[(at + 1) & 0xFFFF] = value >> 8 & 0xFF

    def stub(callee, *words):
        """A callee: the words it reads are recorded; its answer (and what it changes) comes from the script."""
        calls.append((callee, *words))      # (`0EC4`'s last word is the command byte DS:DE88 as it finds it)
        if len(calls) // len(ds):
            raise OverflowError('the screen loop never leaves: a mutant of the model')       # (no call sequence of a case is as long as the segment; the guard keeps a runaway mutant out of memory)
        answer = queue[callee].pop(0) if queue.get(callee) else 0
        effects = {}
        if isinstance(answer, tuple):
            answer, effects = answer
        for at, value in effects.get('ds', {}).items():
            ds[at] = value
        if 'ptr' in effects:
            ss[words[1]] = effects['ptr']
        return answer

    def region(at):
        """The bytes of the region the far pointer at `at` holds, and its offset."""
        return regions[SEGMENTS[word(at + 2)]], word(at)

    def store(frame, kind, value, holder):
        """`198E`: the holder at frame + 2 * kind - 0x16 and the value at frame + 2 * kind - 0x26 (the caller's frame)."""
        put(frame + 2 * kind - 0x16, holder)
        put(frame + 2 * kind - 0x26, value)

    value = None
    if name == '198E':
        dx = sword(bp + 0xA)
        ax = sword(bp + 8) * 2 & 0xFFFF
        put(sword(bp + 4) + ax - 0x16, dx)
        dx = sword(bp + 6)
        ax = sword(bp + 8) * 2 & 0xFFFF
        put(sword(bp + 4) + ax - 0x26, dx)
        value = (ax, dx)
    elif name == '19B7':
        low = ((sbyte(sword(bp + 4) - 1) - 1) * 16 + 1) & 0xFFFF
        put(bp - 4, low)
        for at in (bp - 0x24, bp - 0x14):
            calls.append(('0222', SS_SEG, at & 0xFFFF, 0x10, 0))
            for k in range(0x10):
                ss[(at + k) & 0xFFFF] = 0
        put(bp - 0x22, 0xFF)
        put(bp - 0x20, 0xFF)
        high = (low + 0xF) & 0xFFFF
        put(bp - 0x28, high)
        if high - low == 0xF:          # (`low <= high`: false when the 16-bit sum wraps)
            row = low
            while True:
                put(bp - 2, row)
                club = ds[(row + TABLE) & 0xFFFF]
                clubs, base = region(CLUB12_AT)
                at = (base + 12 * club - 12) & 0xFFFF
                put(bp - 0x2C, at)
                put(bp - 0x2A, word(CLUB12_AT + 2))
                for kind, field, width, larger in CATEGORIES:
                    found = clubs[(at + field) & 0xFFFF] | (clubs[(at + field + 1) & 0xFFFF] << 8 if width == 2 else 0)
                    held = sword(bp + 2 * kind - 0x26)
                    if found > held if larger else found < held:
                        calls.append(('198E', club, kind, found, bp))
                        store(bp, kind, found, club)
                if row == high:
                    break
                row = (row + 1) & 0xFFFF
        for kind in range(1, 9):
            put(bp - 2, kind)
            holder = sword(bp + 2 * kind - 0x16)
            if holder != 0:
                stub('0EE3', holder, kind + 5, 0x3E)
                stub('07C9', SS_SEG, bp - 0x126, 0, sword(bp + 2 * kind - 0x26))
                stub('0283', SS_SEG, bp - 0x126, kind + 5, 0x50, DS_SEG, SCREEN)
        ss[(bp - 0x25) & 0xFFFF] = (sbyte(sword(bp + 4) - 1) - 1) & 0xFF
        for row in range(1, 5):
            put(bp - 2, row)
            recs, base = region(REC_AT)
            put(bp - 0x2A, base)
            put(bp - 0x28, word(REC_AT + 2))
            at = (base + ((sbyte(bp - 0x25) - 0x100 * (sbyte(bp - 0x25) > 0x7F)) << 2) + row) & 0xFFFF
            if recs[(at + 0x2F) & 0xFFFF] != 0:
                stub('0EE3', recs[(at + 0x2F) & 0xFFFF], row + 0x10, 0x3E)
                stub('07C9', SS_SEG, bp - 0x12A, 0, recs[(at + 0x43) & 0xFFFF])
                stub('0283', SS_SEG, bp - 0x12A, row + 0x10, 0x50, DS_SEG, SCREEN)
    elif name == '1C5B':
        for row in range(1, 21):
            put(bp - 2, row)
            player = word(IDS + 0x28 * (ss[(bp + 6) & 0xFFFF] - 0x100 * (ss[(bp + 6) & 0xFFFF] > 0x7F)) + 2 * row)
            put(bp - 4, player)
            players, base = region(P8_AT)
            at = (base + (player << 3)) & 0xFFFF
            position = players[(at + 6) & 0xFFFF]
            stub('0C6F', ds[(KIND + position) & 0xFFFF], SS_SEG, bp - 0x104, ds[(KIND2 + position) & 0xFFFF])
            stub('041B', ds[(KIND + position) & 0xFFFF], SS_SEG, bp - 0x104, row + 3, 4, DS_SEG, SCREEN)
            stub('44DC', SS_SEG, bp - 0x104, player)
            stub('039D', SS_SEG, bp - 0x104, row + 3, 6, DS_SEG, SCREEN)
            extra, base15 = region(P15_AT)
            stub('07C9', SS_SEG, bp - 0x104, 0, extra[(base15 + 15 * player + 5) & 0xFFFF])
            stub('0283', SS_SEG, bp - 0x104, row + 3, 0x24, DS_SEG, SCREEN)
            stub('0EE3', players[at], row + 3, 0x12)
    elif name == '1D7A':
        recs, base = region(REC_AT)
        put(bp - 8, base)
        put(bp - 6, word(REC_AT + 2))
        gate = recs[base] < 9
        if stub('0098', st['ax'] & 0xFF00 | gate, CS_SEG, 0x1D50) & 0xFF:
            return value, calls, {'ds': ds, 'regions': {k: bytes(v) for k, v in regions.items()}, 'ss': ss}
        stub('0085')
        put(bp - 4, 1)
        for _ in range(5):          # (the counter k = 1 ... 5 lives at bp - 1 and the callee's read of it is not modelled: the byte is rewritten below)
            stub('4694', SS_SEG, bp - 4)
        ss[(bp - 1) & 0xFFFF] = 1
        club = ds[(recs[(base + 4) & 0xFFFF] + DIVISION) & 0xFFFF]
        if club != 0:
            clubs, base62 = region(CLUB62_AT)
            ss[(bp - 1) & 0xFFFF] = (clubs[(base62 + 0x3E * club - 7) & 0xFFFF] + 1) & 0xFF
        while True:
            stub('052F', DS_SEG, 0x3376, DS_SEG, SCREEN)
            stub('052F', DS_SEG, 0x6322, DS_SEG, SCREEN)
            division = (sbyte(bp - 1) - 1) & 0xFFFF
            sign = division & 0x80
            di = (division & 0xFF) - 0x100 * (sign != 0)             # `cbw` and the index in 16 bits
            stub('041B', 0xFF00 * (sign != 0) | ds[(di + LETTER) & 0xFFFF], DS_SEG, ((di << 4) + TITLE) & 0xFFFF, 1, 0x29, DS_SEG, SCREEN)
            stub('1C5B', division, bp)
            stub('19B7', bp)
            stub('0A12', word(SCREEN + 2), word(SCREEN), word(SCREEN - 2), word(SCREEN - 4), 0xFA0)
            stub('099B')
            if ds[GATE] == 2:
                ds[GATE] = 6
            elif 0xE <= ds[GATE] <= 0xF:
                ds[GATE] = 5
            stub('0EC4', SS_SEG, bp - 1, 5, ds[GATE])
            if ds[GATE] == 1:
                break
    else:
        raise KeyError(name)
    return value, calls, {'ds': ds, 'regions': {k: bytes(v) for k, v in regions.items()}, 'ss': ss}
