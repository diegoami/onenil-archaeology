"""T457: the rules of four routines of the match area (a model, checked against the routines' machine code).

`rule(name, args, ds, regions, script)` returns (the routine's answer or None, the calls to the stubs in order, ds, regions). `args` are the words in the order pushed. `regions` holds the players (`D7BE`: 15 bytes each), the 8-byte records (`D7BA`), the results (`D7CE`),
the calendar (`D7CA`) and the group table (`DCB6`: 12 bytes a row), and `row` (the caller's row of player words); `script` gives `1B55:4F89(player)` and `1B55:4E81(player)` (the low bytes of the answers).
"""
SIDES, SLOT_WORD, OWN = 0xD6DE, 0xD6E0, 0xD6DD        # DS:D6DE + side (a count), DS:D6E0 + side (a count), DS:D6DD (a count)
GROUP = 0xDCA5                                          # DS:DCA5 + j (j = 1 ... 8): the club of the group table's row j
ROLES, ROLE_ROW = 0xD9A, 0xDA6                          # DS:0D9A: a Pascal string of role characters; DS:0DA6 + 14 role + class: a rating
ANSWERING = ('4F89', '4E81')
SIZES = {'players': 0x4000, 'records': 0x2000, 'results': 0x2000, 'calendar': 0x1000, 'table': 0x100, 'row': 0x100}       # the regions' sizes: a region not given is zeros


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def put16(buf, at, v):
    buf[at & 0xFFFF], buf[(at + 1) & 0xFFFF] = v & 0xFF, (v >> 8) & 0xFF


def signed_byte(v):
    v &= 0xFF
    return v - 256 if v > 127 else v


def rule(name, args, ds, regions, script):
    ds = bytearray(ds)
    regions = {k: bytearray(bytes(regions.get(k, b'')).ljust(size, b'\0')) for k, size in SIZES.items()}
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        if not answers:
            raise ValueError('the script is exhausted')
        return answers.pop(0) & 0xFF

    answer = None
    if name == '4759':
        side = signed_byte(args[0])
        answer = (ds[(SLOT_WORD + side) & 0xFFFF] + ds[OWN] - ds[(SIDES + side) & 0xFFFF]) & 0xFFFF
    elif name == '186C':
        at = (args[0] * 15) & 0xFFFF
        players = regions['players']
        if ds[OWN]:
            players[(at + 4) & 0xFFFF] = (players[(at + 4) & 0xFFFF] + 1) & 0xFF
            put16(players, at, u16(players, at) + 1)
    elif name == '24C3':
        club, week = args
        stored = regions['results'][(club * 0x3A + week - 0x3B) & 0xFFFF]
        low, high = stored & 0xF, stored >> 4
        home = away = None                     # the club and its opponent are rows of the group table (a club not in it is not checked)
        for j in range(1, 9):
            if ds[GROUP + j] == club:
                home = j
        opponent = regions['calendar'][(club * 0xAE + week * 3 - 0xB0) & 0xFFFF]
        for j in range(1, 9):
            if ds[GROUP + j] == opponent:
                away = j
        table = regions['table']

        def at(row, k):
            return (row * 12 - 12 + k) & 0xFFFF

        def inc(row, k, by=1):
            table[at(row, k)] = (table[at(row, k)] + by) & 0xFF

        def add_word(row, k, by):
            put16(table, at(row, k), u16(table, at(row, k)) + by)
        inc(home, 0)
        inc(away, 0)
        add_word(home, 8, low)
        add_word(away, 10, low)
        add_word(home, 10, high)
        add_word(away, 8, high)
        if low > high:
            inc(home, 2)
            inc(home, 1, 2)
            inc(away, 7)
        elif low == high:
            inc(home, 4)
            inc(home, 1)
            inc(away, 5)
            inc(away, 1)
        else:
            inc(home, 6)
            inc(away, 3)
            inc(away, 1, 2)
    elif name == '500B':
        seg, off, last, role = args
        sub = bytes([role & 0xFF])             # 26C9:0C6F makes it the one-character string
        text = bytes(ds[(ROLES + 1) & 0xFFFF:(ROLES + 1 + ds[ROLES]) & 0xFFFF])
        pos = text.find(sub) + 1
        best = bestval = 0
        row, records = regions['row'], regions['records']
        for j in range(12, last + 1):
            player = u16(row, off + 2 * j - 2)
            if ask('4F89', player):
                continue
            value = ds[(ROLE_ROW + role * 14 + records[(player * 8 + 7) & 0xFFFF]) & 0xFFFF]
            if pos > 0:
                if (1 if pos > 3 else 0) != ask('4E81', player):
                    value >>= 1
            if value > bestval:
                best, bestval = j, value
        answer = best
    else:
        raise ValueError(name)
    return answer, calls, ds, {k: bytes(v) for k, v in regions.items()}
