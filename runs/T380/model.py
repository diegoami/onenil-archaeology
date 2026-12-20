"""T380: the rule of the computer club's team selection `0AB9:9CAC(club)` (the claim of the goalkeeper and bench slots after the helpers) and the club's reset `0AB9:9EF3(club)` (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` (the club number,), `st` {'ds': the 64 KiB data segment, 'regions': clubs, players, extra, 'frame', 'ax'}, `script` {the helper's name: the AX it answers, in order}.
The helpers are stubs: a call is (its name, the words pushed; the caller's frame pointer is 'BP'); `99C4(k, BP)` and `9B42(BP)` are near calls, `4F89(id)`, `4B4A(id, 1)` and `53FB(id)` far.
It returns (None, the calls made in order, the state after).
"""
CLUBS = 0x40                # the offset the club table's pointer holds (DS:D7C2): the record of club c starts at CLUBS + 0x3E c - 0x3E
PLAYERS = 0x20              # DS:D7BA, the 8-byte player records
EXTRA = 0x40                # DS:D7BE, the 0xF-byte player records
CLUB_SIZE = 0x3E
COUNT = 0x32                # the club record's byte: the number of squad words
GROUP = 7                   # the player record's byte +7: 0 for a goalkeeper
RESET_BYTE = 0xA            # the 0xF-byte record's byte cleared by the reset
SCRATCH = 0xD076            # DS:D076, 14 bytes cleared by the selection
SCRATCH_SIZE = 14


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    clubs = bytearray(st['regions']['clubs'])
    players = bytes(st['regions']['players'])
    extra = bytearray(st['regions']['extra'])
    queue = {k: list(v) for k, v in script.items()}
    calls = []
    (club,) = args
    base = CLUBS + CLUB_SIZE * club - CLUB_SIZE
    n = clubs[base + COUNT]

    def helper(stub, *words):
        calls.append((stub, *words))
        return (queue.get(stub) or [0]).pop(0)

    def slot(k):
        return clubs[base + 2 * k - 2] | clubs[base + 2 * k - 1] << 8

    def goalkeeper(k):
        return not players[PLAYERS + slot(k) * 8 + GROUP]

    def value(k):
        return helper('4B4A', slot(k), 1)

    def swap(a, b):
        for i in range(2):
            x, y = base + 2 * a - 2 + i, base + 2 * b - 2 + i
            clubs[x], clubs[y] = clubs[y], clubs[x]

    if name == '9EF3':
        for k in range(1, n + 1):
            if slot(k):
                extra[EXTRA + slot(k) * 15 + RESET_BYTE] = 0
                helper('53FB', slot(k))
    elif name == '9CAC':
        ds[SCRATCH:SCRATCH + SCRATCH_SIZE] = bytes(SCRATCH_SIZE)
        for k in range(12, n + 1):
            helper('99C4', k, 'BP')
        helper('9B42', 'BP')

        def value_pair(j, k):
            vj = value(j)
            return value(k) > vj

        def keeper(k):
            """The slot 12: an unavailable player is replaced; a goalkeeper candidate takes it from an outfielder, or from a goalkeeper of less value."""
            if helper('4F89', slot(12)) & 0xFF:
                return True
            if not goalkeeper(k):
                return False
            return not goalkeeper(12) or value_pair(12, k)

        for j in (13, 14):
            for k in range(15, n + 1):
                if goalkeeper(j) or helper('4F89', slot(j)) & 0xFF or (not goalkeeper(k) and value_pair(j, k)):
                    swap(j, k)
        for k in range(15, n + 1):
            if keeper(k):
                swap(12, k)
    else:
        raise KeyError(name)
    return None, calls, {'ds': ds, 'regions': {'clubs': bytes(clubs), 'players': players, 'extra': bytes(extra)}, 'frame': bytearray(st['frame'])}
