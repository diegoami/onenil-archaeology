"""T535: the rules of the runtime's random generator (`24BC:0CDC`, `0D01`, `0D1C`, `0CA0`) and of the set and string helpers `26C9:0C81`, `0D94`, `0DAA` in plain Python."""
M16 = 0xFFFF
DS, S1, S2, S3 = 0x2864, 0x4000, 0x5000, 0x6000
SEEDPTR = 0xDE84
MULTIPLIER, INCREMENT = 0x7ABD, 0x1B0F


class State:
    def __init__(self, mem):
        self.mem = mem                                   # {segment base: bytearray}
        self.events = []

    def region(self, seg, off):
        for base in (S1, S2, S3, DS):
            d = (seg - base) * 16 + off
            if 0 <= d < 0x10000:
                return base, d
        raise KeyError(f'{seg:04X}:{off:04X}')

    def rd8(self, seg, off):
        b, d = self.region(seg, off & M16)
        return self.mem[b][d]

    def rd16(self, seg, off):
        return self.rd8(seg, off) | self.rd8(seg, off + 1) << 8

    def wr8(self, seg, off, v):
        b, d = self.region(seg, off & M16)
        self.mem[b][d] = v & 0xFF

    def wr16(self, seg, off, v):
        self.wr8(seg, off, v)
        self.wr8(seg, off + 1, v >> 8)


def step(x):
    """the generator's word: x' = x * 0x7ABD + 0x1B0F modulo 2^16"""
    return (x * MULTIPLIER + INCREMENT) & M16


def rand_from(st, seg, off, n):
    """`0CDC`: the seed at seg:off advances; the answer is the high word of the new seed times n, plus 1 (1 .. n; for n = 0 it is 1): AX = DX = that value"""
    x = step(st.rd16(seg, off))
    st.wr16(seg, off, x)
    r = (x * n >> 16) + 1 & M16
    return {'ax': r, 'dx': r}


def rand(st, n):
    """`0D01`: `0CDC` on the seed named by the far pointer at DS:DE84"""
    return rand_from(st, st.rd16(DS, SEEDPTR + 2), st.rd16(DS, SEEDPTR), n)


def one_chance(st, n):
    """`0D1C`: one draw of `0D01(n)`: AL = 1 when the answer is 1; AH keeps the answer's high byte (AX = 1 when the answer is 1, else its high byte with AL = 0)"""
    r = rand(st, n)['ax']
    return {'ax': 1 if r == 1 else r & 0xFF00}


def init(st):
    """`0CA0`: clears DS:DE88, DE8C, DE8E and the 86 bytes at DEA4, saves the keyboard vector 9 at DS:DEFA and installs the handler 24BC:0AD0 for it"""
    for off in (0xDE8E, 0xDE8C, 0xDE88):
        st.wr16(DS, off, 0)
    for k in range(0x56):
        st.wr8(DS, 0xDEA4 + k, 0)
    st.events.append(('getvec', (0xDEFA, DS, 9)))
    st.events.append(('setvec', (0x0AD0, 0x24BC, 9)))


def chars_to_string(st, dest, src, count):
    """`0C81`: a Pascal string from `count` characters: the length byte is the low byte of the count, the bytes copied are the whole count"""
    ds, do = dest
    ss, so = src
    st.wr8(ds, do, count)
    for k in range(count):
        st.wr8(ds, do + 1 + k, st.rd8(ss, so + k))


def empty_set(st, dest, low):
    """`0D94`: a 32-byte set: the first word is the argument, the other 30 bytes 0"""
    ds, do = dest
    st.wr16(ds, do, low)
    for k in range(2, 32):
        st.wr8(ds, do + k, 0)


def include(st, dest, element):
    """`0DAA`: the element (a byte) added to the set at dest: bit (element & 7) of byte (element >> 3)"""
    ds, do = dest
    off = do + ((element & 0xFF) >> 3)
    st.wr8(ds, off, st.rd8(ds, off) | 1 << (element & 7))
