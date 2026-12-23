"""T486: the rules of `1B55:74AF` (with `7478`, `7432`), the two squad sorts `7541`, `7688`, the timer interrupt `1998:0000`, the card step `1998:12BE`, the empty `2316:0000` and the start-up's allocations `2317:0000`."""
M16 = 0xFFFF
DS, S1, S2, S3 = 0x2864, 0x4000, 0x5000, 0x6000
SS = 0x9000
ALLOCATIONS = ((0xD7A6, 0x1EA4), (0xD7AA, 0x0F51), (0xD7AE, 0x0F51), (0xD7B2, 0x0B00), (0xD7B6, 0x00B0), (0xD7BA, 0x7A88), (0xD7BE, 0xE5BF), (0xD7C2, 0x2AA0), (0xD7C6, 0x0840), (0xD7CA, 0x77A0),
               (0xD7CE, 0x27E0), (0xD7D2, 0x00F7), (0xDCB6, 0x0060), (0xDCBC, 0x06EA), (0xDCC0, 0x1FA0), (0xDCC4, 0x00BC), (0xDCC8, 0x0FA4), (0xDCCC, 0x2B03), (0xDCD0, 0x03E9), (0xDCD4, 0x03E9),
               (0xDCDC, 0x01D0), (0xDCE2, 0x4674))


class State:
    def __init__(self, mem):
        self.mem = mem
        self.events = []

    def region(self, seg, off):
        for base in (S1, S2, S3, DS, SS):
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


def pointer(st, at):
    return st.rd16(DS, at + 2), st.rd16(DS, at)


def signed(v):
    return v - 0x100 if v & 0x80 else v


def level(st, club):
    """the address of the club's byte +0x38 (its record of 62 bytes, numbered from 1)"""
    seg, off = pointer(st, 0xD7C2)
    return seg, off + 62 * (club - 1) + 0x38 & M16


def cap_level(st, which, cap):
    """`7478`: the club number at byte 2 which - 6 of the record at DS:DCBC has its level made at most `cap` (both signed)"""
    seg, off = pointer(st, 0xDCBC)
    club = st.rd8(seg, off + 2 * which - 6)
    at = level(st, club)
    if signed(st.rd8(*at)) > cap:
        st.wr8(*at, cap)


def lift(st, value):
    """`7432`: the first club of the list at DS:D7D5 from index 18 whose level is above `value` is made `value`"""
    i = 0x12
    while True:
        at = level(st, st.rd8(DS, 0xD7D5 + i))
        if signed(st.rd8(*at)) > value:
            st.wr8(*at, value)
            return
        i += 1


def qualify(st):
    """`74AF`"""
    seg, off = pointer(st, 0xDCBC)
    d7e6, d7e7 = st.rd8(DS, 0xD7E6), st.rd8(DS, 0xD7E7)
    first = st.rd8(seg, off + 3)
    if signed(st.rd8(*level(st, first))) == 6 or d7e6 == first:
        cap_level(st, 4, 7)
    second = st.rd8(seg, off + 1)
    if signed(st.rd8(*level(st, second))) < 8 or d7e6 == second:
        cap_level(st, 3, 8)
    if signed(st.rd8(*level(st, d7e7))) <= 8:
        lift(st, 8)


def key(st, list_at, i):
    """the byte +6 of the 8-byte record (DS:D7BA) of the player the list's i-th word names (from 1)"""
    player = st.rd16(list_at[0], list_at[1] + 2 * i - 2)
    seg, off = pointer(st, 0xD7BA)
    return st.rd8(seg, off + (player * 8 & M16) + 6)


def swap(st, list_at, frame, i, j):
    """the list words i and j and the parent frame's saved bytes i and j are exchanged"""
    seg, off = list_at
    a, b = st.rd16(seg, off + 2 * i - 2), st.rd16(seg, off + 2 * j - 2)
    st.wr16(seg, off + 2 * i - 2, b)
    st.wr16(seg, off + 2 * j - 2, a)
    x, y = st.rd8(SS, frame + i - 13), st.rd8(SS, frame + j - 13)
    st.wr8(SS, frame + i - 13, y)
    st.wr8(SS, frame + j - 13, x)


def quicksort(st, frame, lo, hi):
    """`7541`: Wirth's quicksort of the list words lo..hi (ascending by `key`), the pivot the key of the middle element; the saved bytes follow"""
    list_at = st.rd16(SS, frame + 10), st.rd16(SS, frame + 8)
    i, j = lo, hi
    pivot = key(st, list_at, (lo + hi & M16) >> 1)
    while True:
        while key(st, list_at, i) < pivot:
            i += 1
        while key(st, list_at, j) > pivot:
            j -= 1
        if i <= j:
            swap(st, list_at, frame, i, j)
            i, j = i + 1, j - 1
        if i > j:
            break
    if lo < j:
        quicksort(st, frame, lo, j)
    if i < hi:
        quicksort(st, frame, i, hi)


def bubble(st, frame, lo, hi):
    """`7688`: a bubble sort of the list words lo..hi, ascending by `key` and stable; the saved bytes follow"""
    list_at = st.rd16(SS, frame + 10), st.rd16(SS, frame + 8)
    for i in range(lo + 1, hi + 1):
        for j in range(hi, i - 1, -1):
            if key(st, list_at, j) < key(st, list_at, j - 1):
                swap(st, list_at, frame, j - 1, j)


def tick(st):
    """the timer interrupt `1998:0000`: the word DS:D088 counts down to 0; the word DS:0D5A runs 1..64; on every tick but the one that wraps it, the dword at DS:DE26 counts down to 0"""
    if st.rd16(DS, 0xD088) > 0:
        st.wr16(DS, 0xD088, st.rd16(DS, 0xD088) - 1)
    if st.rd16(DS, 0x0D5A) == 0x40:
        st.wr16(DS, 0x0D5A, 1)
        return
    st.wr16(DS, 0x0D5A, st.rd16(DS, 0x0D5A) + 1)
    seg, off = pointer(st, 0xDE26)
    value = st.rd16(seg, off) | st.rd16(seg, off + 2) << 16
    if 0 < value < 0x80000000:
        value -= 1
        st.wr16(seg, off, value)
        st.wr16(seg, off + 2, value >> 16)


def cards(st, player):
    """`12BE`: the flags byte +0xB of the player's 15-byte record (DS:D7BE); bit n is numbered 1..8"""
    seg, off = pointer(st, 0xD7BE)
    at = off + 15 * player + 0x0B

    def test(n):
        return st.rd8(seg, at) >> (n - 1) & 1

    def set_bit(n):
        st.wr8(seg, at, st.rd8(seg, at) | 1 << (n - 1))

    def clear(n):
        st.wr8(seg, at, st.rd8(seg, at) & ~(1 << (n - 1)))
    clear(2)
    clear(8)
    if test(6):
        set_bit(8)
    clear(6)
    if test(5):
        if not test(4):
            set_bit(4)
        else:
            set_bit(8)
            clear(4)
    clear(5)


def empty(st):
    """`2316:0000`: nothing"""


def allocate(st):
    """`2317:0000`: twenty-two blocks, `24BC:1485(pointer variable, size)` in this order"""
    for at, size in ALLOCATIONS:
        st.events.append(('alloc', (size, at, DS)))
