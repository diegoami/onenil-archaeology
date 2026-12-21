"""T411: the goal-chance contest `0AB9:D983(n)` of the watched engine: a model checked against its machine code (`chance_oracle.py`).

`data` is the data segment's whole image. The function returns (the calls the stubs see, the data segment after it).
"""


def word(data, at):
    return data[at & 0xFFFF] | data[(at + 1) & 0xFFFF] << 8


def signed(v):
    return (v ^ 0x8000) - 0x8000


def chances(data, n, values):
    """For each of the `n` rounds (none for 0) and each side `t` = 0, 1 (with `u = t ^ 1`, the other side), three draws of `232A:076D` are compared, each pair as signed words (the second draw must be above the first):
    `random(DS:D67C[u])` against `random(DS:D67C[t])`, then `random(DS:D678[u])` against `random(DS:D680[t])`, then `random(DS:D674[u])` against `random(DS:D680[t])`; the first failure ends the side's try,
    and when all three pass the byte `DS:D085 + t + 1` is incremented (a chance for the side `t`)."""
    data = bytearray(data)
    events = []

    def draw(at):
        events.append(('random', (word(data, at),)))
        return signed(values['random'].pop(0) & 0xFFFF)

    for _ in range(n & 0xFFFF):
        for t in (0, 1):
            u = t ^ 1
            first, second = draw(0xD67C + 2 * u), draw(0xD67C + 2 * t)
            if second <= first:
                continue
            first, second = draw(0xD678 + 2 * u), draw(0xD680 + 2 * t)
            if second <= first:
                continue
            first, second = draw(0xD674 + 2 * u), draw(0xD680 + 2 * t)
            if second <= first:
                continue
            data[0xD085 + t + 1] = (data[0xD085 + t + 1] + 1) & 0xFF
    return events, bytes(data)
