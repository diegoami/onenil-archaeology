"""T523: the rules of the 26C9 runtime routines `0353` (the heap allocator), `0218` and `021F` (hex digits), `0B53`, `0B6D`, `0BD2` (Pascal strings) and `0C44` (string comparison) in plain Python."""
M16 = 0xFFFF
DS, S1, S2, S3 = 0x2864, 0x4000, 0x5000, 0x6000
HEAPPTR, HEAPEND, FREELIST, WANTED = 0xA4F8, 0xA4FC, 0xA500, 0xFB72
HIT = {}


def hit(name, times=1):
    HIT[name] = HIT.get(name, 0) + times


class Fail(Exception):
    pass


class State:
    def __init__(self, mem, script=None):
        self.mem = mem                                   # {segment base: bytearray}
        self.script = {k: list(v) for k, v in (script or {}).items()}
        self.events = []
        self.steps = 0

    def region(self, seg, off):
        for base in (S1, S2, S3, DS):
            d = (seg - base) * 16 + off
            if 0 <= d < 0x10000:
                return base, d
        raise Fail(f'unmapped {seg:04X}:{off:04X}')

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

    def apply(self, mem):
        """the effects of HeapError on the data segment (linear addresses)"""
        for a, raw in mem.items():
            self.mem[DS][a - DS * 16:a - DS * 16 + len(raw)] = raw


def norm_size(n):
    """`04DC`: the size rounded up to a multiple of 8 bytes, as (0 or 8 bytes, paragraphs)"""
    v = n + 7
    return v & 8, v >> 4


def advance(lo, hi, off, seg):
    """the 'normalized' pointer arithmetic of the allocator: add al,0xF0 / adc dx,0 / and al,0xF"""
    a = (lo + off) & M16
    d = (hi + seg) & M16
    t = (a & 0xFF) + 0xF0
    a = a >> 8 << 8 | (t & 0xF)
    d = (d + (t >> 8)) & M16
    return a, d


def heap_error(st, size):
    """the far function at `DS:A508` (HeapError), called with the wanted size: its answer in AL"""
    st.events.append(('heaperror', {'arg': size}))
    st.steps += 1
    if st.steps > 20:
        raise Fail('loop')
    fx = st.script['heaperror'].pop(0)
    st.apply(fx.get('mem', {}))
    return fx['regs']['ax'] & 0xFF


def alloc(st, regs):
    """`0353`: GetMem(AX): returns (DX, AX, carry); DX:AX is the block (nil for size 0 or a HeapError answer of 1)"""
    size = regs['ax']
    if size == 0:
        hit('alloc: size 0')
        return 0, 0, False
    st.wr16(DS, WANTED, size)
    while True:
        lo, hi = norm_size(size)
        off, seg = FREELIST, DS
        while True:
            prev_off, prev_seg = off, seg
            off, seg = st.rd16(prev_seg, prev_off), st.rd16(prev_seg, prev_off + 2)
            if seg == st.rd16(DS, HEAPPTR + 2):
                break
            have_lo, have_hi = st.rd16(seg, off + 4), st.rd16(seg, off + 6)
            if hi > have_hi or (hi == have_hi and lo > have_lo):
                continue
            link = st.rd16(seg, off), st.rd16(seg, off + 2)
            if (hi, lo) != (have_hi, have_lo):
                hit('alloc: a free block split')
                left = have_lo - lo
                rest_hi = (have_hi - hi - (1 if left < 0 else 0)) & M16
                rest_lo = left & 0xF
                new_off, new_seg = advance(lo, hi, off, seg)
                st.wr16(new_seg, new_off, link[0])
                st.wr16(new_seg, new_off + 2, link[1])
                st.wr16(new_seg, new_off + 4, rest_lo)
                st.wr16(new_seg, new_off + 6, rest_hi)
                link = new_off, new_seg
            else:
                hit('alloc: a free block of exactly the size')
            st.wr16(prev_seg, prev_off, link[0])
            st.wr16(prev_seg, prev_off + 2, link[1])
            return seg, off, False
        new_off, new_seg = advance(lo, hi, off, seg)
        end_off, end_seg = st.rd16(DS, HEAPEND), st.rd16(DS, HEAPEND + 2)
        if (new_seg, new_off) <= (end_seg, end_off):
            hit('alloc: from the heap top')
            st.wr16(DS, HEAPPTR, new_off)
            st.wr16(DS, HEAPPTR + 2, new_seg)
            st.wr16(prev_seg, prev_off, new_off)
            st.wr16(prev_seg, prev_off + 2, new_seg)
            heap_error(st, 0)
            return seg, off, False
        al = heap_error(st, st.rd16(DS, WANTED))
        if al == 0:
            hit('alloc: heap overflow, carry')
            return None, None, True
        if al == 1:
            hit('alloc: heap error answers nil')
            return 0, 0, False
        hit('alloc: heap error asks to retry')
        size = st.rd16(DS, WANTED)


def hex2(st, regs, value):
    """`021F`: AL as two hexadecimal digits (each through `022A`)"""
    for nibble in (value >> 4, value & 0xF):
        ch = (nibble + 0x30) & 0xFF
        if ch >= 0x3A:
            ch = (ch + 7) & 0xFF
        st.events.append(('int21', {'ah': 6, 'dl': ch}))
        regs['ax'] = 0x0600 | ch
        regs['dx'] = regs['dx'] & 0xFF00 | ch
    regs['cx'] = regs['cx'] & 0xFF00 | 4


def put_hex_byte(st, regs):
    hex2(st, regs, regs['ax'] & 0xFF)


def put_hex_word(st, regs):
    """`0218`: AX as four hexadecimal digits, the high byte first"""
    ax = regs['ax']
    hex2(st, regs, ax >> 8)
    hex2(st, regs, ax & 0xFF)


def str_copy(st, dst, src):
    """`0B53`: the Pascal string at src (length and characters) copied to dst, byte by byte forward"""
    ds, do = dst
    ss, so = src
    n = st.rd8(ss, so)
    st.wr8(ds, do, n)
    for k in range(n):
        st.wr8(ds, do + 1 + k, st.rd8(ss, so + 1 + k))


def str_assign(st, src, dst, limit):
    """`0B6D`: the string at src assigned to the string variable at dst of the given capacity: the length is cut to it"""
    ss, so = src
    ds, do = dst
    length = st.rd8(ss, so)
    n = min(length, limit)
    hit('str_assign: cut to the capacity', length - n)
    st.wr8(ds, do, n)
    for k in range(n):
        st.wr8(ds, do + 1 + k, st.rd8(ss, so + 1 + k))


def str_append(st, dst, src):
    """`0BD2`: the string at src appended to the string at dst, the total cut to 255 characters"""
    ds, do = dst
    ss, so = src
    old = st.rd8(ds, do)
    n = st.rd8(ss, so)
    total = min(old + n, 255)
    hit('str_append: cut at 255', old + n - total)
    n = total - old
    st.wr8(ds, do, total)
    for k in range(n):
        st.wr8(ds, do + 1 + old + k, st.rd8(ss, so + 1 + k))


def str_compare(st, one, two):
    """`0C44`: compares the two Pascal strings character by character, the shorter first when equal: returns (equal, less) as the flags the caller tests"""
    a = [st.rd8(one[0], one[1] + 1 + k) for k in range(st.rd8(one[0], one[1]))]
    b = [st.rd8(two[0], two[1] + 1 + k) for k in range(st.rd8(two[0], two[1]))]
    for x, y in zip(a, b):
        if x != y:
            return False, min(x, y) == x
    return len(a) == len(b), len(a) < len(b)
