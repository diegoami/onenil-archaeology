"""T440: the rules of `06E8:2FB1` (the player-card / bid screen loop), `1998:1394`, `1B55:3CE5`, `1B55:724A`, `1B55:53FB` and `24BC:0D3F` (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` the words in the order pushed (a far pointer a pair (segment, offset)); `st` {'ds': the 64 KiB data segment, 'regions': players, extra, plist, cfg, 'ax'};
`script` {the callee's name: the AX it answers, in order; '099B:key': the bytes the key read stores at DS:DE88}.
A callee call is (its name, the words it reads in the order pushed). It returns (the value, the calls made in order, the state after); the value is AL for `3CE5` and `724A`, AX for `0D3F`, else None.
The screen is not modelled: the callees draw, the model checks the order and the arguments of their calls, the data read, the bytes written and the answers used.
"""
DS_SEG = 0x2864
SS_SEG = 0x9000
START = 0xFFF0
PLAYERS_AT = 0xD7BA         # DS:D7BA, the far pointer to the 8-byte player records
EXTRA_AT = 0xD7BE           # DS:D7BE, the far pointer to the 0xF-byte player records
PLIST_AT = 0xD7AA           # DS:D7AA, the far pointer to the byte list (one byte per player)
CFG_AT = 0xD7D2             # DS:D7D2, the far pointer to the record whose byte +0xF5 3CE5 tests
SEGMENTS = {0x6000: 'players', 0x6400: 'extra', 0x5800: 'plist', 0x5000: 'cfg'}
KEY = 0xDE88                # the last key
ENTER = 0xD                 # the Enter key
FLIP = 0x9A2A               # DS:9A2A, the byte 2FB1 flips on each Enter
TEXT = 0xDD5C               # DS:DD5C and DD58: far pointers to the screen's two text planes
PLANE = 0xDD58
ROLE = 6                    # the 8-byte record's byte +6
SEED = 0xDE84               # DS:DE84, the far pointer to the generator's seed word
LIST_TABLE = 0x8708         # DS:8708 + b, the table of 724A


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    regions = {k: bytearray(v) for k, v in st['regions'].items()}
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def word(at):
        return ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 8

    def call(stub, *words):
        """A callee: the words it reads are recorded, its answer is the next scripted AX."""
        calls.append((stub, *words))
        return (queue.get(stub) or [0]).pop(0) & 0xFFFF

    def where(at, index, add):
        """The region and the offset of the far pointer at `at` plus `index` (16-bit)."""
        return regions[SEGMENTS[word(at + 2)]], (word(at) + index + add) & 0xFFFF

    def read(at, index, add):
        region, offset = where(at, index, add)
        return region[offset]

    def write(at, index, add, value):
        region, offset = where(at, index, add)
        region[offset] = value

    def far(at, add=0):
        return word(at + 2), (word(at) + add) & 0xFFFF

    value = None
    if name == '2FB1':
        (seg2, off2), (seg1, off1), club = args
        buffer = START - 2 * 5 - 2 - 2 - 0x104
        ds[FLIP] = 0
        while True:
            if not queue.get('099B:key') and ds[KEY] == ENTER:
                raise RuntimeError('the loop does not end')
            call('95B3', club)
            call('052F', seg1, off1, DS_SEG, TEXT)
            call('052F', seg2, off2, DS_SEG, TEXT)
            answer = call('724A', club, read(PLAYERS_AT, 8 * club, ROLE))
            letter = read(PLIST_AT, club, 0) | club & 0xFF00
            call('0C6F', answer, SS_SEG, buffer, letter)
            call('041B', answer, SS_SEG, buffer, 7, 0x3B, DS_SEG, TEXT)
            call('44DC', SS_SEG, buffer, club)
            call('039D', SS_SEG, buffer, 7, 0x3D, DS_SEG, TEXT)
            call('0A12', *far(TEXT), *far(PLANE), 0xFA0)
            call('099B')
            keys = queue.get('099B:key') or []
            if keys:
                ds[KEY] = keys.pop(0) & 0xFF
            if ds[KEY] != ENTER:
                break
            ds[FLIP] = 0 if ds[FLIP] else 1
    elif name == '1394':
        club, = args
        write(EXTRA_AT, 15 * club, 8, 0)
        wait = call('4E0C', club) & 0xFF
        write(EXTRA_AT, 15 * club, 0xE, call('076D', (0x14 - wait) & 0xFFFF) & 0xFF)
    elif name == '3CE5':
        a8, a6, a4 = args
        buffer = START - 2 * 3 - 2 - 2 - 0x24
        value = 0
        if read(CFG_AT, 0, 0xF5):
            call('0568')
            call('052F', DS_SEG, 0x26D0, DS_SEG, TEXT)
            call('0F3B', a8, 0x19, 0x31)
            call('0EE3', a6, 0x19, 0x35)
            call('3B02', a4, 0x19, 0x1D)
            call('01C2', *far(TEXT, 0xF00), *far(PLANE, 0xF00), 0xA0)
            call('0D94', SS_SEG, buffer, 2)
            call('0795', SS_SEG, buffer)
            call('0598')
            value = 1
    elif name == '724A':
        club, b = args
        if read(EXTRA_AT, 15 * club, 8) == 0:
            value = 6
        else:
            kind = read(EXTRA_AT, 15 * club, 0xB)
            if call('0259', 8, kind) & 0xFF or call('0259', 6, kind) & 0xFF:
                value = 5
            elif call('0259', 2, kind) & 0xFF:
                value = 4
            else:
                value = ds[(LIST_TABLE + b) & 0xFFFF]
    elif name == '53FB':
        club, = args
        if call('4E0C', club) & 0xFF < 4:
            call('53C6', club)
        role = read(PLAYERS_AT, 8 * club, ROLE)
        mark = far(EXTRA_AT, 15 * club + 0xA)
        if role in (0, 1, 3, 4):
            call('00D5', 5, *mark)
            call('00D5', 1, *mark)
        elif role == 2:
            call('00D5', 5, *mark)
            call('00D5', 6, *mark)
            call('00D5', 2, *mark)
    elif name == '0D3F':
        answer = call('0CDC', *far(SEED), 2)
        value = answer & 0xFF00 | (answer == 1)
    else:
        raise KeyError(name)
    return value, calls, {'ds': ds, 'regions': {k: bytes(v) for k, v in regions.items()}}
