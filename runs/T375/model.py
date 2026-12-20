"""T375: two scene-entry routines of the watched engine: a model checked against their machine code (`scene_oracle.py`).

`data` is the data segment's whole image; the state holds `p15` ({id: bytes}) and `clubs` ({club: 62 bytes}); `entry` is the 25 bytes of the scene entry. Each function returns (the calls the stubs see, the answer).
"""


def word(data, at):
    return data[at & 0xFFFF] | data[(at + 1) & 0xFFFF] << 8


def signed(b):
    return (b ^ 0x80) - 0x80


def attribute(state, data, entry, number, values):
    """`1A4C(number, entry)`: the byte of `24BC:0259`, asked for the entry's player (the number 0..3, or 4 while `DS:D6DD` is not 0, with the player's `p15[+0xA]`) or, for the others, for the entry's club (the byte 57 of the club's record)."""
    events = []
    pid = word(entry, 0xE)
    if number == 4 and data[0xD6DD] == 0:
        return events, 0                                                             # 1A50-1A61
    if number < 5:
        byte = state['p15'][pid][0xA]
        events.append(('count', (byte, number + 4)))                                 # 1A85: `0259(p15[+0xA], number + 4)`
        if values['count'].pop(0) & 0xFF:
            events.append(('count', (byte, number)))                                 # 1AA6: `0259(p15[+0xA], number)`
            return events, values['count'].pop(0) & 0xFF
    events.append(('side', ()))                                                      # 1AB9: `1CBB(entry)`
    side = values['side'].pop(0) & 0xFF
    club = data[0xD6E4 + 2 * side]
    events.append(('count', (state['clubs'][club][57], number)))                     # 1AD3: `0259(club record byte 57, number)`
    return events, values['count'].pop(0) & 0xFF


def strength(state, data, entry, number, values, fill):
    """`1AE2(number, entry)`: the rating: a base from the player's `p15[+6]` (below 0x20: signed byte + 1; else 0 or 0x20 + the fill word by `DS:D1CE[club is DS:D6E6 ? 1 : 0]`), plus 0x20 for a number from 0x15 or the signed byte `p15[+8]`; scaled by
    `9F6E(player, number)` (halved when the entry's byte +0x16 is set): `(base * v >> 8) + (v >> 2)`; plus the entry's byte +0x12 when `DS:09FB + number` is set; a tenth more when the entry's byte +7 is below 12 and `DS:0D29` is set; at least 1."""
    pid = word(entry, 0xE)
    rec = state['p15'][pid]
    p8 = state['p8'][pid]
    if signed(rec[6]) < 0x20:
        t = (signed(rec[6]) + 1) & 0xFFFF
    else:
        same = int(p8[0] == word(data, 0xD6E6))
        if data[(0xD1CE + same) & 0xFFFF] == 0:
            t = (fill + 0x20) & 0xFFFF
        else:
            t = 0
    if number >= 0x15:
        t = (t + 0x20) & 0xFFFF
    else:
        t = (t + signed(rec[8])) & 0xFFFF
    events = [('rate', (number, pid))]                                               # 1B60: `9F6E(player, number)`
    v = values['rate'].pop(0) & 0xFFFF
    if entry[0x16] != 0:
        v >>= 1
    t = ((((t * v) & 0xFFFF) >> 8) + (v >> 2)) & 0xFFFF
    if data[(0x9FB + number) & 0xFFFF] != 0:
        t = (t + entry[0x12]) & 0xFFFF
    if entry[7] < 0xC and data[0xD29] != 0:
        t = (t + (t >> 4)) & 0xFFFF
    if t < 1:
        t = 1
    return events, t
