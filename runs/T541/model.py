"""T541 (F536): the rules the finding states, checked against the machine code by `check.py`."""


def d1ce(this_human, level, other_human):
    """The byte `DS:D1CE[side]` (`86E9`): 0 only for a computer club of level 0 facing a human club."""
    if this_human or level != 0 or not other_human:
        return 1
    return 0


def weight(tables, position, second, number):
    """`9F6E`'s weight `t2`: `tables` are the data segment's bytes from `DS:957D`."""
    column = tables[22 * position + number]
    return tables[0x96B1 - 0x957D + 22 * second + column]


def rating(tables, flags, number, *, position, second, p84, confidence, energy, index, bonus, halved, flag,
           d29, stale):
    """`1AE2(number, record)`; `confidence` and `energy` are signed bytes, `stale` the stack word."""
    if confidence < 0x20:
        base = confidence + 1
    else:
        base = stale + 0x20 if flag == 0 else 0
    base += 0x20 if number >= 0x15 else energy
    value = (weight(tables, position, second, number) * (p84 + 1) >> 5) & 0xFFFF
    if halved:
        value >>= 1
    total = ((((base & 0xFFFF) * value) & 0xFFFF) >> 8) + (value >> 2)
    if flags[number]:
        total += bonus
    total &= 0xFFFF
    if index < 12 and d29:
        total = (total + (total >> 4)) & 0xFFFF
    return max(total, 1)


def passes(value, bound):
    """`1BD6`: how many of the draws 0 ... `bound` - 1 the rating beats."""
    return sum(1 for draw in range(bound) if value > draw)


def goal_mark(value, bound):
    """The chance of `D1C9` at `2D4B` (`D0B7` clear, `1CEC` false): the rating test, else a 1-in-4 draw."""
    chance = min(value, bound) / bound
    return chance + (1 - chance) / 4


def formation_offsets(table, positions):
    """`3155` for one side: `table` are the 28 bytes at `DS:0A3A`; `positions` the eleven in slot order."""
    out = []
    for slot, position in enumerate(positions):
        across, along = (b - 256 if b > 127 else b for b in table[2 * position:2 * position + 2])
        if slot and [across, along] == out[-1]:
            if abs(across) > 4:
                across -= 3 if across > 0 else -3
                out[-1][1] -= 3
            else:
                across += 3
                out[-1][0] -= 3
        out.append([across, along])
    return [tuple((v + 128) % 256 - 128 for v in pair) for pair in out]
