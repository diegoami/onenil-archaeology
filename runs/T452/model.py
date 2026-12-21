"""T452: the rules of `0AB9:78B7` (one step of the key loop of a screen: the text line, one key and the action it selects) and `1B55:3B99` (the writer of a fixture's two calendar entries) (a model,
checked against the routines' machine code).

`rule(name, args, st, script)`: `args` the words in the order pushed (`78B7()`, `3B99(A, B, week, kind, flag)`); `st` {'ds': the 64 KiB data segment, 'regions': cfg, cal, 'ax'}; `script` {the callee's name:
the AX it answers, in order}. A callee call is (its name, the words it reads in the order pushed).
It returns (None, the calls made in order, the state after): neither routine answers a value that a caller uses.
What the callees do (the text, the key read, the actions) is not modelled: the model checks the order and the arguments of their calls, the data read, the bytes written and the answers used.
"""
DS_SEG = 0x2864
SS_SEG = 0x9000
START = 0xFFF0
CFG_AT = 0xD7D2             # DS:D7D2, the far pointer to the record whose byte +2 is the number of the text line
CAL_AT = 0xD7CA             # DS:D7CA, the far pointer to the calendar block (0xAE bytes a club, 3 bytes a week)
SEGMENTS = {0x4000: 'cfg', 0x6000: 'cal'}
KEY = 0xDE88                # DS:DE88, the last key
SEED_AT = 0xD0C0            # DS:D0C0, a far pointer 78B7 passes on for the keys 5 and 6
SIGNS = 0xA338              # DS:A338 + (key = 6), the signed byte 78B7 passes with the pointer
HALT = 0xD074               # DS:D074, the flag after which 78B7 calls 022E
TAIL = 0xD1CC               # DS:D1CC, the flag tested when there is no key
VENUES = 0x113C             # DS:113C ... 113F, the venue nibbles of 3B99 (home, home single, away, away single)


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

    if name == '78B7':
        table, offset = region(CFG_AT)
        number = table[(offset + 2) & 0xFFFF]
        buffer = START - 2 - 2 - 0x102
        if number == 0:
            call('041B', 0xE, 0xAB9, 0x78AC, 0x19, 0x17, DS_SEG, 0xDD58)
        else:
            difference = (0x1E - number) & 0xFFFF
            call('07C9', 0xE, SS_SEG, buffer, 0xFFFF * (number > 0x1E), difference)
            call('0BD2', 0xE, SS_SEG, buffer, 0xAB9, 0x78B2)
            call('041B', 0xE, SS_SEG, buffer, 0x19, 0x17, DS_SEG, 0xDD58)
        if ask('0C58') & 0xFF:
            call('022E')
            stale = ask('099B') & 0xFF00
            key = ask('1986', stale | ds[KEY]) & 0xFF
            if key == 0x20:
                call('0B53')
            elif key == 7:
                if number < 0x1E:
                    table[(offset + 2) & 0xFFFF] = number + 1
            elif key == 8:
                if number > 0:
                    table[(offset + 2) & 0xFFFF] = number - 1
            elif key == 5 or key == 6:
                sign = ds[SIGNS + (ds[KEY] == 6)]
                call('048C', word(SEED_AT + 2), word(SEED_AT), 0, 4, sign | 0xFF00 * (sign > 0x7F))
                call('03BB')
            elif key == 2 or key == 1:
                call('D5D6', 1)
            elif key == 0xD1:
                call('0256')
            elif key == 0x52:
                call('DB68')
            elif key == 0xD2:
                call('00AB')
                call('0116', 0)
        elif ds[TAIL]:
            call('DB68')
        if ds[HALT]:
            call('022E')
    elif name == '3B99':
        first, second, week, kind, flag = [a & 0xFF for a in args]
        single = int(kind == 3 and week > 0x19 or kind == 4 and week > 0x29 or kind == 6 and week == 0x39 or kind == 7 and week == 0x30)
        table, offset = region(CAL_AT)

        def entry(club, other, venue):
            at = (offset + 0xAE * club + 3 * week + 0xFF4F) & 0xFFFF
            table[(at + 1) & 0xFFFF] = other
            table[at] = kind
            table[(at + 2) & 0xFFFF] = (16 * flag + ds[VENUES + single + venue]) & 0xFF

        entry(first, second, 0)
        entry(second, first, 2)
    else:
        raise KeyError(name)
    return None, calls, {'ds': ds, 'regions': {k: bytes(v) for k, v in regions.items()}}
