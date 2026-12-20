"""T395: the match-message routine `0AB9:0577()` of the watched engine: a model checked against its machine code (`message_oracle.py`).

The routine builds Pascal strings in its own frame with the runtime's string routines of `26C9` and hands them to other routines. The model keeps the frame as bytes (`FRAME` below the frame pointer `bp`, filled
with the state's fill byte) and re-implements those string routines on it, so what the callees see (each event carries the frame at the call) is compared byte for byte.
"""
FRAME = 0x40A
SS, DS, CS = 0, 0, 0            # the oracle's segments, set through `configure`


def configure(ss, ds, cs):
    global SS, DS, CS
    SS, DS, CS = ss, ds, cs


def word(data, at):
    return data[at & 0xFFFF] | data[(at + 1) & 0xFFFF] << 8


class Frame:
    """The frame (offsets from `bp`), the data segment (read) and the code constants (read)."""

    def __init__(self, data, code, fill, names, table):
        self.mem = bytearray([fill]) * FRAME
        self.data, self.code, self.names, self.table = data, code, names, table

    def get(self, ref):
        kind, at = ref
        if kind == 'f':
            return self.mem[self.slot(at)]
        if kind == 'd':
            return self.data[at & 0xFFFF]
        if kind == 'c':
            return self.code.get(at)
        if kind == 'n':
            return self.names[at]
        raise ValueError(kind)

    def put(self, ref, value):
        self.mem[self.slot(ref[1])] = value & 0xFF

    @staticmethod
    def slot(at):
        if not -FRAME <= at < 0:
            raise IndexError(f'the frame offset {at} is outside the routine\'s frame')
        return at + FRAME

    def at(self, ref, k):
        return (ref[0], ref[1] + k)

    def text(self, ref):
        return bytes(self.get(self.at(ref, 1 + k)) for k in range(self.get(ref)))

    def copy_bytes(self, dst, src, count):
        for k in range(count):                                                    # `rep movsb`, forward
            self.put(self.at(dst, k), self.get(self.at(src, k)))

    # the runtime's string routines of 26C9
    def load(self, dst, src):                                                    # 0B53
        n = self.get(src)
        self.put(dst, n)
        self.copy_bytes(self.at(dst, 1), self.at(src, 1), n)

    def cat(self, dst, src):                                                     # 0BD2
        have, add = self.get(dst), self.get(src)
        self.put(dst, have + add)                                                # a result above 255 characters is not modelled: 0BD2 caps it at 255
        self.copy_bytes(self.at(dst, have + 1), self.at(src, 1), add)

    def store(self, src, dst, limit):                                            # 0B6D
        n = min(self.get(src), limit & 0xFF)
        self.put(dst, n)
        self.copy_bytes(self.at(dst, 1), self.at(src, 1), n)

    def sub(self, dst, src, index, count):                                       # 0B91
        n2 = max(0, min(self.get(src) - index + 1, count))                      # an index from 1 and a count from 0: the routine's only use
        self.put(dst, n2)
        self.copy_bytes(self.at(dst, 1), self.at(src, index), n2)

    def chars(self, dst, src, count):                                            # 0C81
        self.put(dst, count)
        self.copy_bytes(self.at(dst, 1), src, count)

    def snapshot(self):
        return bytes(self.mem)


def message(state, data, code, values, bp, fill):
    """Returns (the calls the stubs see: (name, words, bp, frame), the data segment after it)."""
    data = bytearray(data)
    f = Frame(data, code, fill, state['names'], state['table'])
    events = []

    def call(name, words):
        events.append((name, tuple(w & 0xFFFF for w in words), bp, f.snapshot(), (word(data, 0xDF02), word(data, 0xDF04))))

    def fp(off):
        return (bp + off) & 0xFFFF

    T1, T2, T3, S, U, V, W = ('f', -0x20A), ('f', -0x30A), ('f', -0x40A), ('f', -0x88), ('f', -0x10A), ('f', -0x210), ('f', -0x310)

    def name_of(club):
        return ('n', ((club * 16 - 16) & 0xFFFF))

    def const(at):
        return ('c', at)

    def ok(name, words):
        call(name, words)
        return values[name].pop(0) & 0xFF

    def text_result(name, words, dst):
        call(name, words)
        s = values[name].pop(0)
        f.put(dst, len(s))
        for k, c in enumerate(s):
            f.put(f.at(dst, 1 + k), c)

    def check_text():                                                            # `232A:11E3(S + 1, S[0])`
        return ok('ok11e3', (f.get(S), fp(-0x87), SS))

    def setflag(value):
        f.put(('f', -6), value)
        return value

    def setword(off, value):
        f.put(('f', off), value & 0xFF)
        f.put(('f', off + 1), (value >> 8) & 0xFF)

    def club_number(at):
        return word(data, at)

    if ok('ok126d', ()) == 0:
        if ok('ok06e5', (0x502, CS)) == 0:
            return events, bytes(data)
    call('f0555', (0xDD58, DS, 0x52C, CS, 0x19))
    data[0xDF02:0xDF04] = bytes(2)
    saved = word(data, 0xDF04)
    setword(-2, saved)
    data[0xDF04:0xDF06] = (4).to_bytes(2, 'little')
    flag = setflag(ok('ok11e3', (2, 0x970, DS)))
    f.load(T1, name_of(club_number(0xD6E6)))
    f.cat(T1, const(0x53A))
    f.cat(T1, name_of(club_number(0xD6E4)))
    f.chars(T2, ('d', 0x970), 2)
    f.cat(T1, T2)
    f.store(T1, S, 0x80)
    flag = setflag(check_text())
    game0 = state['game'][0]
    index = (club_number(0xD6E6) * 0xAE + game0 * 3 - 0xB1) & 0xFFFF
    table_byte = state['table'][index] if index < len(state['table']) else 0
    call('f142b', (game0, table_byte))                                           # the pushed bytes' high halves are not compared
    call('f005a', (fp(-0x20A), SS))
    f.chars(T3, ('d', 0x970), 2)
    f.cat(T2, T3)
    f.store(T2, S, 0x80)
    a = check_text()
    if a != 0:
        flag = setflag(int(ok('ok11e3', (2, 0x970, DS)) != 0))
    else:
        flag = setflag(0)
    f.put(S, 0)
    limit = word(data, 0x380)
    setword(-0x10C, limit)
    i = 1
    if i <= limit:
        setword(-4, i)
        for _ in range(4000):                                                      # a bound for a wrong end marker, not behaviour
            entry = (0xA52A + 6 * i) & 0xFFFF
            if data[entry] == 0xFF:
                i = 0x6A4
                setword(-4, i)
            else:
                f.load(W, S)
                text_result('line', (bp, i), V)
                f.cat(W, V)
                f.store(W, S, 0x80)
                if i < limit:                                                      # the signed compare of a limit from 0x8000 is not modelled
                    f.load(V, S)
                    f.cat(V, const(0x543))
                    f.store(V, S, 0x80)
                if f.get(S) >= 0x48:
                    k = 0x48
                    f.put(('f', -5), k)
                    while f.get(f.at(S, k)) != 0x20:
                        k = (k - 1) & 0xFF
                        f.put(('f', -5), k)
                    f.sub(V, S, k + 1, (f.get(S) - k) & 0xFFFF)
                    f.store(V, U, 0x80)
                    f.put(S, k - 1)
                    f.load(W, S)
                    f.chars(V, ('d', 0x970), 2)
                    f.cat(W, V)
                    f.store(W, S, 0x80)
                    if flag != 0:
                        flag = setflag(check_text())
                    f.store(U, S, 0x80)
                if i == limit:
                    f.load(W, S)
                    f.chars(V, ('d', 0x970), 2)
                    f.cat(W, V)
                    f.store(W, S, 0x80)
                    if flag != 0:
                        flag = setflag(check_text())
            if i == limit:
                break
            i = (i + 1) & 0xFFFF
            setword(-4, i)
        else:
            raise RuntimeError('the list loop does not end')
    if flag != 0:
        flag = setflag(ok('ok11e3', (2, 0x970, DS)))
    f.load(T1, const(0x547))
    f.cat(T1, name_of(club_number(0xD6E6)))
    f.cat(T1, const(0x555))
    text_result('num', (data[0xD0C5], 0), T2)
    f.cat(T1, T2)
    f.cat(T1, const(0x555))
    f.cat(T1, name_of(club_number(0xD6E4)))
    f.cat(T1, const(0x555))
    text_result('num', (data[0xD0C4], 0), T3)
    f.cat(T1, T3)
    f.store(T1, S, 0x80)
    if flag != 0:
        a = check_text()
        flag = setflag(int(a != 0 and ok('ok11e3', (1, 0x972, DS)) != 0))
    if flag == 0:
        call('f0702', (0x557, CS))
    data[0xDF04:0xDF06] = saved.to_bytes(2, 'little')
    return events, bytes(data)
