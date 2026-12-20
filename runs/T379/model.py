"""T379: the best-of-role search `0AB9:1455(side, number, role)` of the watched engine: a model checked against its machine code (`best_oracle.py`).

`data` is the data segment's whole image. The function returns (the calls the stubs see, the data segment after it).
"""
ENTRY = 0xCCEF


def word(data, at):
    return data[at & 0xFFFF] | data[(at + 1) & 0xFFFF] << 8


def best_of_role(data, role, number, side, values):
    """The cache word `DS:CF5C + 10 side + 2 role` is cleared; then for the entries `DS:0D56[side] + k`, `k` from `DS:09F6[role == 5] + 1` to 11 (none when that start is above 11): a player for whom `1B55:4F89` answers 0
    (available) becomes the cached player when the cache is empty or when `1AE2(number, its entry)` is above `1AE2(number, the cached player's entry)` (the entry is `8973(cached player)`)."""
    data = bytearray(data)
    events = []
    cell = (0xCF5C + 10 * side + 2 * role) & 0xFFFF
    data[cell:cell + 2] = bytes(2)
    k = data[0x9F6 + int(role == 5)] + 1
    if k > 11:
        return events, bytes(data)
    while True:
        record = (ENTRY + 0x19 * (data[0xD56 + side] + k)) & 0xFFFF
        pid = word(data, record + 0xE)
        events.append(('avail', (pid,)))
        if values['avail'].pop(0) & 0xFF == 0:
            cached = word(data, cell)
            take = cached == 0
            if not take:
                events.append(('entry', (cached,)))
                other = (ENTRY + 0x19 * (values['entry'].pop(0) & 0xFFFF)) & 0xFFFF
                events.append(('rate', (number, other)))
                first = values['rate'].pop(0) & 0xFFFF
                events.append(('rate', (number, record)))
                second = values['rate'].pop(0) & 0xFFFF
                take = second > first
            if take:
                data[cell:cell + 2] = pid.to_bytes(2, 'little')
        if k == 11:
            break
        k += 1
    return events, bytes(data)
