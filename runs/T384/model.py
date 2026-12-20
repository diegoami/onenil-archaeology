"""T384: the rule of the timer restore `1998:00CD` and of the computer clubs' match preparation `1998:0C7A` with its formation step `1998:0C23` (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` () for `00CD` and `0C7A`, (club, formation byte) for `0C23`; `st` {'ds': the 64 KiB data segment, 'regions': clubs, players, extra, 'frame', 'ax'}, `script` {the helper's name: the AX it answers, in order}.
A port write is ('out', port, value), the DOS set-vector call ('int21', 0x25, AL, DS, DX); the helpers are stubs: a call is (its name, the words pushed).
It returns (None, the calls made in order, the state after).
"""
TIMER_MODE, TIMER_PORT = 0x43, 0x40
TIMER_VECTOR = 0x1C
SAVED_VECTOR = 0xD1D0       # DS:D1D0 (offset) and D1D2 (segment): the old timer vector (F347)
CLUBS = 0x40                # the offset the club table's pointer holds (DS:D7C2) and its segment
CLUBS_SEG = 0x5400
PLAYERS = 0x20              # DS:D7BA, the 8-byte player records
EXTRA = 0x40                # DS:D7BE, the 0xF-byte player records
CLUB_SIZE = 0x3E
FORMATION = 0x39            # the club record's byte +0x39
FIXTURE = 0xD6E4            # DS:D6E4 and D6E6, the two clubs of the fixture
FORMATION_OF_CLUB = 0xD885  # DS:D885 + club: the club's formation number A
FORMATION_BYTE = 0x93F7     # DS:93F7 + A
ROLES = 0x9404              # DS:9404 + 14 A + slot: the role of a slot
ROLE_SIZE = 14
SQUAD = 20                  # the squad slots the clearing covers
STARTERS = 11
RESET_BYTE = 0xA            # the 0xF-byte record's byte cleared
ROLE_BYTE = 6               # the player record's byte +6 (the position)


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    clubs = bytearray(st['regions']['clubs'])
    players = bytearray(st['regions']['players'])
    extra = bytearray(st['regions']['extra'])
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def word(at):
        return ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 8

    def helper(stub, *words):
        calls.append((stub, *words))
        return (queue.get(stub) or [0]).pop(0)

    def base(club):
        return (CLUBS + CLUB_SIZE * club - CLUB_SIZE) & 0xFFFF

    def slot(club, k):
        return clubs[base(club) + 2 * k - 2] | clubs[base(club) + 2 * k - 1] << 8

    def formation_step(club, formation):
        clubs[base(club) + FORMATION] = formation & 0xFF
        for k in range(1, SQUAD + 1):
            if slot(club, k):
                helper('53FB', slot(club, k))

    if name == '00CD':
        calls += [('out', TIMER_MODE, 0x36), ('out', TIMER_PORT, 0xFF), ('out', TIMER_PORT, 0xFF)]
        calls.append(('int21', 0x25, TIMER_VECTOR, word(SAVED_VECTOR + 2), word(SAVED_VECTOR)))
    elif name == '0C23':
        formation_step(*args)
    elif name == '0C7A':
        for side in range(2):
            club = word(FIXTURE + 2 * side)
            if helper('0E7A', club) & 0xFF:
                continue
            for k in range(1, SQUAD + 1):
                extra[(EXTRA + slot(club, k) * 15 + RESET_BYTE) & 0xFFFF] = 0
            number = ds[FORMATION_OF_CLUB + club]
            formation_step(club, ds[FORMATION_BYTE + number])
            helper('7777', CLUBS_SEG, base(club), club)
            for k in range(1, STARTERS + 1):
                players[(PLAYERS + slot(club, k) * 8 + ROLE_BYTE) & 0xFFFF] = ds[(ROLES + ROLE_SIZE * number + k) & 0xFFFF]
    else:
        raise KeyError(name)
    return None, calls, {'ds': ds, 'regions': {'clubs': bytes(clubs), 'players': bytes(players), 'extra': bytes(extra)}, 'frame': bytearray(st['frame'])}
