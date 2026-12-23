"""T539: the rules of the squad browser's drawing `0AB9:AC87` and of the wrapper `232A:0085`, with the stored-screen decoder `24BC:0000` under `232A:052F`, in plain Python."""
M16 = 0xFFFF
DS, S1, S2, S3 = 0x2864, 0x4000, 0x5000, 0x6000
SCREEN_DD58, SCREEN_DD5C = 0xDD58, 0xDD5C
BLOCK_TITLE, HINT, TRANSFER, VIEW, EXTRA = 0xA2EE, 0x22AC, 0x6322, 0x4924, 0x250A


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


def decode(st, block, dest):
    """`24BC:0000`: the stored screen at DS:block into the buffer at dest. The block: the 1-based start cell (a word), the number of rows, the number of cells a row, then the cells: a byte is a character drawn with
    the current attribute, `FF a` changes the attribute, `00 n` repeats the last cell n times (and makes that cell's attribute current, so an `FF a` just before it is lost). A row ends when exactly its width is drawn; the next starts 160 bytes below."""
    pos = block
    seg, off = dest

    def byte():
        nonlocal pos
        v = st.rd8(DS, pos)
        pos += 1
        return v
    di = off + 2 * ((byte() | byte() << 8) - 1 & M16)
    rows = byte()
    width = byte()
    attribute = last = 0
    for _ in range(rows):
        end = di + 2 * width & M16
        while di & M16 != end:
            v = byte()
            if v == 0xFF:
                attribute = byte()
                continue
            if v == 0:
                count = byte()
                for _ in range(count):
                    st.wr16(seg, di, last)
                    di += 2
                attribute = last >> 8          # the repeat leaves the last cell in AX: its attribute is current again
                continue
            last = attribute << 8 | v
            st.wr16(seg, di, last)
            di += 2
        di += 160 - 2 * width


def pointer(st, at):
    return st.rd16(DS, at + 2), st.rd16(DS, at)


def title_screen(st):
    """`232A:0085`: `052F` on the block DS:A2EE and the buffer named by the far pointer DS:DD58"""
    decode(st, BLOCK_TITLE, pointer(st, SCREEN_DD58))


def draw(st, ptr, mode):
    """`0AB9:AC87(list pointer, mode byte)`"""
    seg, off = ptr
    st.events.append(('list', (off, seg)))
    target = pointer(st, SCREEN_DD5C)
    decode(st, HINT, target)
    slot = st.rd8(DS, 0x037E)
    st.events.append(('panel', (st.rd16(seg, (off + 2 * slot - 2) & M16),)))
    if mode & 0xFF == 0:
        decode(st, TRANSFER, target)
    elif mode & 0xFF == 1:
        decode(st, VIEW, target)
    elif mode & 0xFF == 2:
        decode(st, TRANSFER, target)
        decode(st, EXTRA, target)
    row = slot + 1 + (slot > 11) + (slot > 14)
    st.events.append(('bar', (0x0E, 0x3B, row)))
