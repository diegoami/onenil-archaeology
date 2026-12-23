"""T543: the rules of `24BC:0098` (pad or cut a string to a width), `0FD6` (a string to a zero-ended one), `26C9:0000` (the runtime's entry) and `1999` (the variables cleared) in plain Python."""
M16 = 0xFFFF
DS, S1, S2, S3 = 0x2864, 0x4000, 0x5000, 0x6000
CLEAR_FROM, CLEAR_TO = 0xA530, 0xFB74
VECTORS = (0x00, 0x02, 0x1B, 0x21, 0x23, 0x24, 0x34, 0x35, 0x36, 0x37, 0x38, 0x39, 0x3A, 0x3B, 0x3C, 0x3D, 0x3E, 0x3F, 0x75)
TABLE = 0xFB26
HANDLERS = ((0x00, 0x010C), (0x23, 0x0113), (0x24, 0x00DB), (0x3F, 0x0104))


class State:
    def __init__(self, mem):
        self.mem = mem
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


def pad(st, dest, src, width):
    """`0098`: at dest a string of exactly `width` characters (a byte): the source's first min(width, length) characters, then spaces. The copy of the source cut to 80 that the routine makes first is never read."""
    ds, do = dest
    ss, so = src
    width &= 0xFF
    st.wr8(ds, do, width)
    length = st.rd8(ss, so)
    count = min(width, length)
    for k in range(count):
        st.wr8(ds, do + 1 + k, st.rd8(ss, so + 1 + k))
    for k in range(count, width):
        st.wr8(ds, do + 1 + k, 0x20)


def zero_ended(st, dest, src, local_off):
    """`0FD6`: the source's characters (at most 80) at dest and a zero after them; the answer is the direction flag it leaves: set when dest's offset is not below the local copy's (the backward copy of `01C2`)"""
    ds, do = dest
    ss, so = src
    length = min(st.rd8(ss, so), 80)
    local = [st.rd8(ss, so + 1 + k) for k in range(length)]
    for k, v in enumerate(local):
        st.wr8(ds, do + k, v)
    st.wr8(ds, do + length, 0)
    return {'df': 1 if local_off <= do else 0}


def clear_variables(st):
    """`1999`: the words of DS from A530 up to FB74 are zeroed"""
    for off in range(CLEAR_FROM, CLEAR_TO, 2):
        st.wr16(DS, off, 0)


def entry(st, psp, ss, sp):
    """`26C9:0000`: the runtime's entry, with `psp` in ES, `ss` the stack segment and `sp` the stack pointer at the entry (the far return address already pushed)"""
    st.wr16(DS, 0xA516, psp)
    clear_variables(st)
    st.events.append(('sys00b1', ()))
    top = (((sp + 0x13) & M16) >> 4) + ss & M16
    for off in (0xA4E8, 0xA4EA):
        st.wr16(DS, off, top)
    above = top + st.rd16(DS, 0xA4E2) & M16
    for off in (0xA4EC, 0xA4F6, 0xA4FA, 0xA502):
        st.wr16(DS, off, above)
    st.wr16(DS, 0xA4FE, st.rd16(psp, 2))
    st.wr16(DS, 0xA508, 0x00D6)
    st.wr16(DS, 0xA50A, 0x26C9)
    for i, v in enumerate(VECTORS):
        st.events.append(('int35', (v,)))
        st.wr16(DS, TABLE + 4 * i, 0x200 + v)
        st.wr16(DS, TABLE + 4 * i + 2, 0x1000 + v)
    for number, offset in HANDLERS:
        st.events.append(('int25', (number, 0x26C9, offset)))
    for name, file in (('reset', 0xF926), ('rewrite', 0xFA26)):
        st.events.append(('assign', (0x0263, 0x26C9, file, DS)))
        st.events.append((name, (file, DS)))
