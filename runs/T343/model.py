"""T343: the rule of the post-score strategy routines `0AB9:A23C(side)` and `0AB9:A4F2(arg)`: a model checked against their machine code (`strategy_oracle.py`).

`data` is the data segment's whole image (the committed initial bytes with the state's writes); a state is a dict: `clubs` ({club: 62 bytes}). `update` returns (the events the stubs see, the record's byte +0x39,
`DS:D0CC[side]`, `DS:D0CE[side]`); `choose` returns the events.
"""
SET_BYTE = 0x39        # the club record's strategy flags: a byte, bit `e - 1` for the flag `e` (1 ... 6)


def update(state, data, side, values):
    """`A23C(side)`. `values`: {'strength': [the opposite club's, the own club's], 'random': [two draws]} (consumed in order)."""
    events = []
    club = data[0xD6E4 + 2 * side]                                                    # the word `DS:D6E4 + 2 side`, a club number (below 256)
    flags = state['clubs'][club][SET_BYTE]
    events.append(('setter', (data[0x93F7 + data[0xD885 + club]], club)))              # A265-A282: `1998:0C23(club, DS:93F7[DS:D885[club]])`
    if side == 1:
        flags |= 1                                                                     # A28D-A298: `232A:00D5(rec + 0x39, 1)`: Include
        events.append(('setter', (flags, club)))                                       # A29D-A2B1
    other = data[0xD6E4 + 2 * (0 if side else 1)]                                # A2B6-A2C8: the opposite side's club first
    opposite = values['strength'].pop(0) & 0xFFFF
    events.append(('strength', (other,)))
    limit = data[0xC66 + side]                                                         # A2D4: the byte `DS:0C66[side]`, zero-extended
    own = values['strength'].pop(0) & 0xFFFF
    events.append(('strength', (club,)))
    if (((own - limit) & 0xFFFF) ^ 0x8000) > (opposite ^ 0x8000):                       # A2EC-A2F2: a signed word compare (the sign bit flipped makes it unsigned)
        for _ in range(2):                                                             # A2F4-A318: two draws
            r = values['random'].pop(0) & 0xFFFF
            events.append(('random', (6,)))
            flags |= 1 << ((r - 1) & 15) & 0xFF                                         # A30F: Include(rec + 0x39, r)
        events.append(('setter', (flags, club)))                                       # A31A-A32E
    return events, flags, 0, 0                                                         # A339, A344: `DS:D0CC[side]` and `DS:D0CE[side]` := 0


def is_human(data, club):
    """`1B55:0E7A`: the club is the byte `DS:DCBA` or `DS:DCBB`."""
    return club in (data[0xDCBA], data[0xDCBB])


def choose(data):
    """`A4F2`: `d = D0C4 - D0C5` as bytes taken as signed; for each side `i` = 0, 1 whose club is not a human club: `|d| < 2` -> `A23C(i)`; `|d| = 2` -> `A34D(i, flag)` with the flag 0 when the side's byte `DS:D0C4 + i` is
    above the other's (unsigned), else 1; `|d| > 2` -> `A464(i)` when above, else `A3D6(i)`."""
    events = []
    d = ((data[0xD0C4] ^ 0x80) - 0x80 - ((data[0xD0C5] ^ 0x80) - 0x80)) & 0xFF         # A4F6-A502: two `cwde` (sign extensions of the bytes) and a subtraction, the low byte
    magnitude = abs((d ^ 0x80) - 0x80)                                                 # A526-A52D: the byte as signed, its absolute value
    for i in (0, 1):
        if is_human(data, data[0xD6E4 + 2 * i]):
            continue                                                                   # A516-A523
        above = data[0xD0C4 + i] > data[0xD0C4 + (1 - i)]                              # A557-A567: unsigned
        if magnitude < 2:
            events.append(('update', (i,)))                                            # A538
        elif magnitude == 2:
            events.append(('step_a', (0 if above else 1, i)))                          # A569-A570, A575-A57C: the frame word is not compared
        elif above:
            events.append(('step_c', (i,)))                                            # A59F-A5A4
        else:
            events.append(('step_b', (i,)))                                            # A5A9-A5AE
    return events
