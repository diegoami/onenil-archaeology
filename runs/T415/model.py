"""T415: the squad pass `1998:1897(club, x, y)` and its step `1998:154E(player, flag)` of the watched engine: a model checked against their machine code (`squad_oracle.py`).

`data` is the data segment's whole image; the state holds `p8`, `p15` ({id: bytes}) and `clubs` ({club: 62 bytes}). Each function returns (the calls the stubs see, the data segment, the p8 and p15 records after it).
"""


def word(data, at):
    return data[at & 0xFFFF] | data[(at + 1) & 0xFFFF] << 8


def signed_byte(b):
    return (b ^ 0x80) - 0x80


def signed(v):
    return (v ^ 0x8000) - 0x8000


class Run:
    def __init__(self, state, data, values):
        self.data = bytearray(data)
        self.p8 = {k: bytearray(v) for k, v in state['p8'].items()}
        self.p15 = {k: bytearray(v) for k, v in state['p15'].items()}
        self.state, self.values, self.events = state, values, []

    def ask(self, name, words):
        self.events.append((name, tuple(w & 0xFFFF for w in words)))
        queue = self.values.get(name)
        if queue is None:
            return None
        return queue.pop(0)                                          # an empty queue raises: the states give every answer the routine asks for

    def count(self, pid, number):
        return self.ask('count', (self.p15[pid][0xB], number)) & 0xFF

    def random(self, n):
        return signed(self.ask('random', (n,)) & 0xFFFF)

    def result(self):
        return self.events, bytes(self.data), {k: bytes(v) for k, v in self.p8.items()}, {k: bytes(v) for k, v in self.p15.items()}


def step(state, data, pid, flag, values):
    """`154E(player, flag)`: with the flag 0 and `24BC:0259(p15[+0xB], 2) == 0` the player's `p8[4]` may fall by one (`p15[+0xC] != 0`, `p8[4] > 0x51` and `24BC:0D1C(4) != 0`); otherwise `1B55:5284(player)` gives a new `p8[4]`
    and the old one moves one step toward it (above: +1, below: -1, equal: kept)."""
    r = Run(state, data, values)
    p8, p15 = r.p8[pid], r.p15[pid]
    if flag == 0 and r.count(pid, 2) == 0:
        if p15[0xC] != 0 and p8[4] > 0x51:
            if r.ask('chance', (4,)) & 0xFF != 0:
                p8[4] = (p8[4] - 1) & 0xFF
        return r.result()
    old = p8[4]
    r.events.append(('drift', (pid,)))
    p8[4] = r.values['drift'].pop(0) & 0xFF                          # 5284 writes its answer to p8[4]
    new = p8[4]
    p8[4] = ((old + 1) if new > old else (old - 1) if new < old else old) & 0xFF
    return r.result()


def add_word(rec, at, delta):
    value = (rec[at] | rec[at + 1] << 8) + delta
    rec[at], rec[at + 1] = value & 0xFF, (value >> 8) & 0xFF


def adjust(r, base, delta):
    return r.ask('adjust', ((base + delta) & 0xFFFF,)) & 0xFF


def squad_pass(state, data, club, x, y, values):
    """For the slots 1..20 of the club's record (an empty slot is skipped): the slot's player (`p15`) takes path A (slot below 12, or `24BC:0259(p15[+0xB], 3) != 0`): `186C(player)` when `x != 0xFF`, `14A5(player, 1)`,
    for a human club (`1B55:0E7A`) `p8[3] + 1` while `p8[1] < 0x12` and `p8[3] < 0xFF`, `154E(player, 1)`, and from slot 12 the element 3 of the set `p15[+0xB]` is excluded and `p15[6] := 0DAE(p15[6] + random(2) - random(2))`;
    or path B (the others): `p15[6] := 0DAE(p15[6] + random(2) - random(4))` and `14A5(player, 0)` and, for a human club with `p8[1] > 0x13`, `154E(player, 0)`; then `12BE(player)` and, from slot 12 of a computer club,
    `p8[6] := p8[7]`. Then, when `DS:D6DD` is set and `x != 0xFF`: the first player of the squad (when `p8[7] == 0`) gets `y` more in `p15[+2]` and `p15[+5]` and `p15[6] := 0DAE(p15[6] + random(y))`;
    and while `x > 0` a player of slots 2..11 (`random(10) + 1`) with `p8[7] != 0` that wins `random(p8[4]) > random(DS:D74[p8[6]])` gets `p15[+5]` and `p15[+2]` plus one, `p15[6] := 0DAE(p15[6] + DS:D1A[p8[6]])` and `x` less one."""
    r = Run(state, data, values)
    rec = state['clubs'][club]
    human = int(club in (r.data[0xDCBA], r.data[0xDCBB]))

    def squad(k):
        return rec[2 * k - 2] | rec[2 * k - 1] << 8

    for k in range(1, 21):
        pid = squad(k)
        if pid == 0:
            continue
        p8, p15 = r.p8[pid], r.p15[pid]
        a = k < 12 or r.count(pid, 3) != 0
        if a:
            if x != 0xFF:
                r.ask('part', (pid,))
            r.ask('form', (pid, 1))
            if human:
                if p8[1] < 0x12 and p8[3] < 0xFF:
                    p8[3] += 1
                _sub_step(r, pid, 1)
            if k > 11:
                p15[0xB] &= ~(1 << 2) & 0xFF                                 # `232A:00F8(p15 + 0xB, 3)`: Exclude, the bit of the element 3
                first = r.random(2)
                second = r.random(2)
                p15[6] = adjust(r, signed_byte(p15[6]), second - first)
        else:
            first = r.random(4)
            second = r.random(2)
            p15[6] = adjust(r, signed_byte(p15[6]), second - first)
            r.ask('form', (pid, 0))
            if human and p8[1] > 0x13:
                _sub_step(r, pid, 0)
        r.ask('after', (pid,))
        if k > 11 and not human:
            p8[6] = p8[7]
    if r.data[0xD6DD] == 0 or x == 0xFF:
        return r.result()
    first_pid = squad(1)
    p8, p15 = r.p8[first_pid], r.p15[first_pid]
    if p8[7] == 0:
        add_word(p15, 2, y)
        p15[5] = (p15[5] + y) & 0xFF
        p15[6] = adjust(r, signed_byte(p15[6]), r.random(y))
    while signed(x) > 0:
        pick = r.random(10) + 1
        pid = squad(pick)
        p8, p15 = r.p8[pid], r.p15[pid]
        if p8[7] == 0:
            continue
        low = r.random(word(r.data, 0xD74 + 2 * p8[6]))
        high = r.random(p8[4])
        if high <= low:
            continue
        p15[5] = (p15[5] + 1) & 0xFF
        add_word(p15, 2, 1)
        p15[6] = adjust(r, signed_byte(p15[6]), r.data[0xD1A + p8[6]])
        x = (x - 1) & 0xFFFF
    return r.result()


def _sub_step(r, pid, flag):
    """The call `154E(player, flag)` made from the squad pass: its own events and effects."""
    p8, p15 = r.p8[pid], r.p15[pid]
    if flag == 0 and r.count(pid, 2) == 0:
        if p15[0xC] != 0 and p8[4] > 0x51:
            if r.ask('chance', (4,)) & 0xFF != 0:
                p8[4] = (p8[4] - 1) & 0xFF
        return
    old = p8[4]
    r.events.append(('drift', (pid,)))
    p8[4] = r.values['drift'].pop(0) & 0xFF
    new = p8[4]
    p8[4] = ((old + 1) if new > old else (old - 1) if new < old else old) & 0xFF
