"""T448: the rules of `0AB9:99C4` (the registration of a reserve), `0AB9:9B42` (the starters' pass) and `1B55:4B4A` (a player's value) of the computer club's selection (a model, checked against the
routines' machine code).

`rule(name, args, st, script)`: `args` the words in the order pushed (`99C4(k, F)`, `9B42(F)`, `4B4A(id, mode)`; `F` the caller's frame pointer); `st` {'ds': the 64 KiB data segment, 'regions': players, extra,
clubs, 'parent': the window of the caller's frame, 'ax'}; `script` {the callee's name: the AX it answers, in order}. A callee call is (its name, the words it reads in the order pushed).
It returns (the value, the calls made in order, the state after); the value is AX for `4B4A`, else None.
What the callees do is not modelled: the model checks the order and the arguments of their calls, the data read, the bytes written and the answers used.
"""
PLAYERS_AT = 0xD7BA         # DS:D7BA, the far pointer to the 8-byte player records
EXTRA_AT = 0xD7BE           # DS:D7BE, the far pointer to the 0xF-byte player records
CLUBS_AT = 0xD7C2           # DS:D7C2, the far pointer to the club records (0x3E bytes from the club 1)
GROUPS = 0xD076             # DS:D076 + group, the reserve slot of each group (99C4 writes it)
DIVISOR = 0x1287            # DS:1287, the goalkeeper's divisor of 4B4A
SEGMENTS = {0x6000: 'players', 0x7000: 'extra', 0x4000: 'clubs'}
WINDOW = 0xF7F0             # the stack offset of the harness's window of the caller's frame (the caller's frame pointer is 0xF800: the window's middle)


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    regions = {k: bytearray(v) for k, v in st['regions'].items()}
    parent = bytearray(st['parent'])
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def word(at):
        return ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 8

    def call(stub, *words):
        """A callee: the words it reads are recorded, its answer is the next scripted AX."""
        calls.append((stub, *words))
        return (queue.get(stub) or [0]).pop(0) & 0xFFFF

    def read(at, index, add):
        """The byte at the far pointer at `at` plus `index` plus `add` (16-bit)."""
        return regions[SEGMENTS[word(at + 2)]][(word(at) + index + add) & 0xFFFF]

    def record(club):
        """The offset of the club record: the pointer plus 0x3E * (club - 1)."""
        return (word(CLUBS_AT) + 0x3E * club - 0x3E) & 0xFFFF

    def club(rec, add):
        """The byte of the club record at the offset `rec` plus `add` (16-bit)."""
        return regions[SEGMENTS[word(CLUBS_AT + 2)]][(rec + add) & 0xFFFF]

    def slot(rec, index):
        """The word at the record's offset `rec` plus 2 * index - 2: the player of the squad slot `index`."""
        return club(rec, 2 * index - 2) | club(rec, 2 * index - 1) << 8

    def p8(ident, byte):
        return read(PLAYERS_AT, 8 * ident, byte)

    def p15(ident, byte):
        return read(EXTRA_AT, 15 * ident, byte)

    def parent_at(frame, add):
        """The index in the window of the caller's word at `frame + add`."""
        return frame + add - WINDOW

    def parent_word(frame, add):
        at = parent_at(frame, add)
        return parent[at] | parent[at + 1] << 8

    value = None
    if name == '99C4':
        k, frame = args
        rec = record(parent_word(frame, 4))
        ident = slot(rec, k)
        if not call('4F89', ident) & 0xFF:
            group = p8(ident, 7)
            best = ds[(GROUPS + group) & 0xFFFF]
            if not best or call('4B4A', slot(rec, best), 1) < call('4B4A', ident, 1):
                ds[(GROUPS + group) & 0xFFFF] = k & 0xFF
    elif name == '9B42':
        frame, = args
        rec = record(parent_word(frame, 4))
        seg = word(CLUBS_AT + 2)
        for i in range(1, 12):
            ident = slot(rec, i)
            r = call('9882', ident, seg, rec)
            at = parent_at(frame, -2)
            parent[at], parent[at + 1] = r & 0xFF, r >> 8
            swap = False
            if r:
                mine = call('4B4A', ident, 1)
                other = slot(rec, r)
                swap = call('4B4A', other, 1) > mine or (p8(ident, 7) != p8(ident, 6) and p8(other, 7) == p8(ident, 6))
            if swap:
                call('9A67', i, frame)
            elif call('4F89', ident) & 0xFF or call('4F05', ident) & 0xFF or (i == 1 and p8(ident, 7)):
                if r:
                    call('9A67', i, frame)
                else:
                    r = call('500B', seg, rec, club(rec, 0x32), p8(ident, 6))
                    parent[at], parent[at + 1] = r & 0xFF, r >> 8
                    if r:
                        call('9A67', i, frame)
    elif name == '4B4A':
        ident, mode = args
        if call('4F89', ident) & 0xFF:
            value = 0
        else:
            fitness = p15(ident, 8) - 256 * (p15(ident, 8) > 127)
            form = p15(ident, 6) - 256 * (p15(ident, 6) > 127)
            value = p8(ident, 4) - 62 + fitness
            if form < 0x20:
                value += form
            elif mode & 0xFF and not p8(ident, 7):
                value -= int(value / ds[DIVISOR])        # the signed division truncates toward zero
            elif not p8(ident, 7):
                value += 0x10
            value = min(max(value, 0), 0x100)
            if call('4F05', ident) & 0xFF:
                value //= 2
    else:
        raise KeyError(name)
    return value, calls, {'ds': ds, 'regions': {k: bytes(v) for k, v in regions.items()}, 'parent': bytes(parent)}
