"""T503: the rules of the 26C9 runtime routines `00B1 01F0 01FE 020A 022A 028A 029F 0303 041E 047D 04EE 056C 0571 06A1 06FF 074E` in plain Python (what F498 states), run on the same memory as the machine code.

Memory: the data segment and the three test segments (`rtlib.SEGS`); `State.rd/wr` take (segment, offset) as the program forms them. Registers are a dict of words.
"""
M16 = 0xFFFF
DS, S1, S2, S3 = 0x2864, 0x4000, 0x5000, 0x6000
CS = 0x26C9
FMCLOSED, FMINPUT, FMOUTPUT = 0xD7B0, 0xD7B1, 0xD7B2
HEAPORG, HEAPPTR, HEAPEND, FREELIST, IORESULT, CPU = 0xA4F4, 0xA4F8, 0xA4FC, 0xA500, 0xA51A, 0xA52A


HIT = {}


def hit(name):
    HIT[name] = HIT.get(name, 0) + 1


class Fail(Exception):
    pass


class State:
    def __init__(self, ds, segs, cs_bytes=None, script=None):
        self.mem = {DS: bytearray(ds), S1: bytearray(segs[0]), S2: bytearray(segs[1]), S3: bytearray(segs[2])}
        self.cs = dict(cs_bytes or {})          # {offset: byte} of the code segment's scratch area
        self.script = {k: list(v) for k, v in (script or {}).items()}
        self.events = []
        self.steps = 0

    def region(self, seg, off):
        """the test region holding the pointer (segment values count in paragraphs from the region's base)"""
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

    def effect(self, name, regs):
        fx = self.script[name].pop(0) if self.script.get(name) else {}
        for r, v in fx.get('regs', {}).items():
            regs[r] = v & M16
        for a, raw in fx.get('mem', {}).items():
            lin = a
            for base in (DS, S1, S2, S3):
                if base * 16 <= lin < base * 16 + 0x10000:
                    for i, b in enumerate(raw):
                        self.mem[base][lin - base * 16 + i] = b
                    break
        return fx


def int21(st, ch, regs):
    st.events.append(('int21', 6, ch & 0xFF))
    regs['ax'] = 0x0600 | (regs['ax'] & 0xFF)
    regs['dx'] = (regs['dx'] & 0xFF00) | (ch & 0xFF)


def cpu_probe(st, regs, cpu):
    """`00B1`: the popf test of the flags' top nibble: 8086 (the nibble reads 0xF after a clear), 80286 (it reads 0 after a set), later (it follows what was written)."""
    al = 0 if cpu == '8086' else 1 if cpu == '286' else 2
    regs['ax'] = al
    st.wr8(DS, CPU, al)


def print_asciiz(st, regs):
    """`01F0`: the bytes at CS:BX up to a zero, each to `0232` (DOS console output)."""
    bx = regs['bx']
    while True:
        if bx not in st.cs:
            raise Fail('the string runs out of the code segment')
        al = st.cs[bx]
        regs['ax'] = (regs['ax'] & 0xFF00) | al
        if al == 0:
            break
        int21(st, al, regs)
        bx = (bx + 1) & M16
    regs['bx'] = bx


def set_low(regs, reg, v):
    regs[reg] = (regs[reg] & 0xFF00) | v


def digit_div(st, regs):
    """`020A`: AL / CL, the quotient printed as a digit, the remainder left in AL and AH."""
    al, cl = regs['ax'] & 0xFF, regs['cx'] & 0xFF
    q, r = divmod(al, cl)
    regs['ax'] = r
    int21(st, q + 0x30, regs)
    regs['ax'] = r << 8 | r


def three_digits(st, regs):
    """`01FE`: AL as three decimal digits with leading zeros."""
    set_low(regs, 'cx', 0x64)
    digit_div(st, regs)
    set_low(regs, 'cx', 0x0A)
    digit_div(st, regs)
    r = regs['ax'] & 0xFF
    int21(st, r + 0x30, regs)
    regs['ax'] = r << 8 | r


def hex_digit(st, regs):
    """`022A`: AL (0 .. 0xF, or more: the add of 7 follows the byte compare) as an upper-case hexadecimal digit."""
    al = (regs['ax'] & 0xFF) + 0x30 & 0xFF
    if al >= 0x3A:
        al = al + 7 & 0xFF
    regs['ax'] = (regs['ax'] & 0xFF00) | al
    int21(st, al, regs)


def get_mem(st, regs, args, ret):
    """`028A`: the word argument goes to `0353`; carry from it is run-time error 203, otherwise it returns popping the word (AX is what `0353` left)."""
    ax = args[0]
    regs['ax'] = ax
    st.events.append(('check353', {'ax': ax}))
    fx = st.effect('check353', regs)
    if fx.get('carry'):
        hit('get_mem: carry, run-time error 203')
        regs['ax'] = 0xCB
        regs['cx'], regs['bx'] = ret
        st.events.append(('runerror', 0xCB, ret[0], ret[1]))
        return 'error'


def free_mem_far(st, regs, args, ret):
    """`029F`: FreeMem(ptr, size) as `041E` (AX the size, BX:CX the pointer); carry is run-time error 204."""
    regs['ax'] = args[2]
    regs['cx'], regs['bx'], regs['es'] = args[1], args[0], args[0]
    carry = free_block(st, regs)
    if carry:
        hit('free_far: carry, run-time error 204')
        regs['ax'] = 0xCC
        regs['cx'], regs['bx'] = ret
        st.events.append(('runerror', 0xCC, ret[0], ret[1]))
        return 'error'


def norm_size(ax):
    """`04DC`: the size rounded up to 8 bytes as (paragraphs in DX, 0 or 8 in AX)."""
    v = ax + 7
    return v & 8, v >> 4


def merge(st, regs):
    """`047D`: the block B = BX:CX against its successor ES:DI: not adjacent, B's link becomes the successor; adjacent to the heap top, the top moves down to B; otherwise B absorbs it."""
    ax, dx = regs['di'], regs['es']
    di, es = regs['cx'], regs['bx']
    cx = (regs['cx'] + st.rd16(es, di + 4)) & M16
    bx = (regs['bx'] + st.rd16(es, di + 6)) & M16
    t = (cx & 0xFF) + 0xF0
    cx = cx >> 8 << 8 | (t & 0xF)
    bx = (bx + (t >> 8)) & M16
    if bx != dx or cx != ax:
        hit('merge: not adjacent, linked')
        st.wr16(es, di, ax)
        st.wr16(es, di + 2, dx)
        regs.update(bx=bx, cx=cx, ax=ax, dx=dx, di=di, es=es)
        return
    if dx == st.rd16(DS, HEAPPTR + 2) and ax == st.rd16(DS, HEAPPTR):
        hit('merge: adjacent to the heap top, the top moves down')
        st.wr16(DS, HEAPPTR, di)
        st.wr16(DS, HEAPPTR + 2, es)
        regs.update(bx=bx, cx=cx, ax=ax, dx=dx, di=di, es=es)
        return
    hit('merge: adjacent, absorbed')
    si = ax
    st.wr16(es, di, st.rd16(dx, si))
    st.wr16(es, di + 2, st.rd16(dx, si + 2))
    lo, hi = st.rd16(dx, si + 4), st.rd16(dx, si + 6)
    s_lo = lo + st.rd16(es, di + 4)
    s_hi = (hi + st.rd16(es, di + 6)) & M16
    t = (s_lo & 0xFF) + 0xF0
    s_lo = s_lo >> 8 << 8 | (t & 0xF)
    s_hi = (s_hi + (t >> 8)) & M16
    st.wr16(es, di + 4, s_lo)
    st.wr16(es, di + 6, s_hi)
    regs.update(bx=bx, cx=cx, ax=s_hi, dx=s_lo, di=di, es=es, si=si + 8 & M16)


def free_block(st, regs):
    """`041E`: FreeMem(BX:CX, AX): returns the carry (an invalid pointer)."""
    if regs['ax'] == 0:
        hit('free: size 0')
        return False
    if regs['cx'] & 0xFFF7:
        hit('free: misaligned offset')
        return True
    bx, cx = regs['bx'], regs['cx']
    if (bx, cx) < (st.rd16(DS, HEAPORG + 2), st.rd16(DS, HEAPORG)):
        hit('free: below the heap origin')
        return True
    if (bx, cx) >= (st.rd16(DS, HEAPPTR + 2), st.rd16(DS, HEAPPTR)):
        hit('free: at or above the heap top')
        return True
    ax, dx = norm_size(regs['ax'])
    st.wr16(bx, cx + 4, ax)
    st.wr16(bx, cx + 6, dx)
    di, es = FREELIST, DS
    while True:
        ax, dx = di, es
        di, es = st.rd16(es, di), st.rd16(es, di + 2)
        if bx > es or (bx == es and cx > di):
            continue
        if bx == es and cx == di:
            hit('free: already free')
            regs.update(ax=ax, dx=dx, di=di, es=es, si=es)
            return True
        break
    regs.update(ax=ax, dx=dx, di=di, es=es, si=es, bx=bx, cx=cx)
    pa, pd = ax, dx
    merge(st, regs)
    regs['cx'], regs['bx'] = pa, pd
    regs['ax'], regs['dx'] = regs['di'], regs['es']      # `047D` starts with `mov ax,di; mov dx,es`
    merge(st, regs)
    hit('free: inserted')
    return False


def max_avail(st, regs):
    """`0303`: the largest free block (a byte count in DX:AX): the gap below the heap end and the free list, a block found by its segment against the heap top's."""
    top_o, top_s = st.rd16(DS, HEAPEND), st.rd16(DS, HEAPEND + 2)
    ptr_o, ptr_s = st.rd16(DS, HEAPPTR), st.rd16(DS, HEAPPTR + 2)
    lo = top_o - ptr_o
    hi = (top_s - ptr_s - (1 if lo < 0 else 0)) & M16
    ax, dx = lo & 0xF, hi
    si, ds = st.rd16(DS, FREELIST), st.rd16(DS, FREELIST + 2)
    walked = False
    while ds != ptr_s:
        walked = True
        bh, bl = st.rd16(ds, si + 6), st.rd16(ds, si + 4)
        if not (dx > bh or (dx == bh and ax >= bl)):
            ax, dx = bl, bh
        si, ds = st.rd16(ds, si), st.rd16(ds, si + 2)
        st.steps += 1
        if st.steps > 5000:
            raise Fail('loop')
    r = ((dx << 4) | (dx >> 12)) & M16
    cx = r & 0xFFF0
    dx = r & 0xF
    t = ax + cx
    hit('max: blocks walked' if walked else 'max: empty free list')
    regs.update(ax=t & M16, dx=(dx + (t >> 16)) & M16, cx=cx, bx=ds, si=si, di=ptr_s)


def assign(st, regs, args):
    """`04EE`: Assign(var f: Text; name: String): the 0x80-byte header of a closed text file and the name as a zero-ended string of at most 79 characters."""
    (fs, fo), (ns, no) = args[0], args[1]
    st.wr16(fs, fo, 0)
    st.wr16(fs, fo + 2, FMCLOSED)
    st.wr16(fs, fo + 4, 0x80)
    for k in (6, 8, 10):
        st.wr16(fs, fo + k, 0)
    st.wr16(fs, fo + 12, fo + 0x80)
    st.wr16(fs, fo + 14, fs)
    st.wr16(fs, fo + 16, 0x0ECA)
    st.wr16(fs, fo + 18, CS)
    for k in range(0x14, 0x30, 2):
        st.wr16(fs, fo + k, 0)
    n = st.rd8(ns, no)
    cl = min(n, 0x4F)
    out = fo + 0x30
    i = 0
    while i < cl:
        ch = st.rd8(ns, no + 1 + i)
        if ch == 0:
            break
        st.wr8(fs, out + i, ch)
        i += 1
    st.wr8(fs, out + i, 0)
    regs.update(ax=0, dx=0)


def call_handler(st, es, di, bx):
    """`0602`: the file's far handler at ES:[BX+DI]; its answer, when it is not 0, is the IOResult. Returns True when the answer is 0."""
    st.events.append(('handler', {'bx': bx, 'es': es, 'di': di}))
    r = {}
    st.effect('handler', r)
    if r['ax']:
        st.wr16(DS, IORESULT, r['ax'])
    return r['ax'] == 0


def close_file(st, es, di):
    """`05C6`: Close: an input file through its close handler (+0x1C); an output file through its flush handler (+0x14) first; any other mode is error 0x67."""
    mode = st.rd16(es, di + 2)
    if mode == FMOUTPUT:
        call_handler(st, es, di, 0x14)
    elif mode != FMINPUT:
        raise Fail('05C6 of a file in no mode (error 0x67) is not reached from Reset and Rewrite')
    call_handler(st, es, di, 0x1C)
    st.wr16(es, di + 2, FMCLOSED)


def open_file(st, mode, es, di):
    """`056C` (Reset, mode 0xD7B1) and `0571` (Rewrite, 0xD7B2): an open file is closed first, an unassigned one is error 0x66; BufPos and BufEnd become 0 and the open handler (+0x10) decides: an answer other than 0 leaves the file closed."""
    cur = st.rd16(es, di + 2)
    if cur in (FMINPUT, FMOUTPUT):
        hit('open: an open file is closed first')
        close_file(st, es, di)
    elif cur != FMCLOSED:
        hit('open: not assigned, error 0x66')
        st.wr16(DS, IORESULT, 0x66)
        return
    st.wr16(es, di + 2, mode)
    st.wr16(es, di + 8, 0)
    st.wr16(es, di + 10, 0)
    if not call_handler(st, es, di, 0x10):
        hit('open: the handler failed, the file stays closed')
        st.wr16(es, di + 2, FMCLOSED)
    else:
        hit('open: opened')


def flush(st, regs, es, bx, keep):
    """`0821` stubbed: its call is an event, its effect the script's."""
    st.events.append(('flush', {'es': es, 'bx': bx, **{k: regs[k] for k in keep}}))
    st.effect('flush', regs)
    st.steps += 1
    if st.steps > 400:
        raise Fail('loop')


def read_loop(st, regs):
    """`06A1`: the input file ES:BX is scanned by the routine at CS:AX over its buffer; BufPos moves to where it stopped; a non-zero answer refills (`0821`) and goes on until the buffer is used up."""
    if st.rd16(DS, IORESULT):
        return
    es, bx = regs['es'], regs['bx']
    if st.rd16(es, bx + 2) != FMINPUT:
        hit('read: not an input file, error 0x68')
        st.wr16(DS, IORESULT, 0x68)
        return
    si = st.rd16(es, bx + 8)
    refill = si == st.rd16(es, bx + 10)
    while True:
        if refill:
            hit('read: refilled')
            keep = ('ax', 'cx', 'dx', 'di')
            flush(st, regs, es, bx, keep)
            si = st.rd16(es, bx + 8)
            if si == st.rd16(es, bx + 10):
                return
        buf_off, buf_seg = st.rd16(es, bx + 12), st.rd16(es, bx + 14)
        dxv = buf_off
        end = (st.rd16(es, bx + 10) + dxv) & M16
        start = (si + dxv) & M16
        st.events.append(('fn', {'ax': regs['ax'], 'bx': end, 'si': start, 'dx': dxv, 'es': regs['dx'], 'ds': buf_seg}))
        r = {'ax': regs['ax'], 'si': start, 'es': regs['dx'], 'dx': dxv}
        st.effect('fn', r)
        si = (r['si'] - dxv) & M16
        regs['dx'] = r['es']
        regs['ax'] = r['ax']
        st.wr16(es, bx + 8, si)
        if r['ax'] == 0:
            hit('read: the scan ended')
            regs['si'] = si
            return
        hit('read: the scan asked for more')
        refill = True


def write_spaces(st, regs):
    """`06FF`: DX spaces to the output file ES:BX through its buffer, flushing (`0821`) whenever the buffer fills."""
    if st.rd16(DS, IORESULT):
        return
    es, bx = regs['es'], regs['bx']
    if st.rd16(es, bx + 2) != FMOUTPUT:
        hit('spaces: not an output file, error 0x69')
        st.wr16(DS, IORESULT, 0x69)
        return
    dx = regs['dx']
    while True:
        cx = (st.rd16(es, bx + 4) - st.rd16(es, bx + 8)) & M16
        di = st.rd16(es, bx + 8)
        cx = min(cx, dx)
        dx -= cx
        boff, bseg = st.rd16(es, bx + 12), st.rd16(es, bx + 14)
        pos = (di + boff) & M16
        for k in range(cx):
            st.wr8(bseg, pos + k, 0x20)
        di = (pos + cx - boff) & M16
        st.wr16(es, bx + 8, di)
        regs['cx'], regs['di'], regs['si'], regs['dx'] = 0, di, boff, dx
        if di == st.rd16(es, bx + 4):
            hit('spaces: the buffer full, flushed')
            flush(st, regs, es, bx, ('dx',) if False else ())
        if dx == 0:
            return


def write_bytes(st, regs):
    """`074E`: AX bytes from DX:SI to the output file ES:BX through its buffer, flushing (`0821`) whenever the buffer fills."""
    if st.rd16(DS, IORESULT):
        return
    es, bx = regs['es'], regs['bx']
    if st.rd16(es, bx + 2) != FMOUTPUT:
        hit('bytes: not an output file, error 0x69')
        st.wr16(DS, IORESULT, 0x69)
        return
    ax, si, src = regs['ax'], regs['si'], regs['dx']
    while True:
        cx = (st.rd16(es, bx + 4) - st.rd16(es, bx + 8)) & M16
        di = st.rd16(es, bx + 8)
        cx = min(cx, ax)
        ax -= cx
        boff, bseg = st.rd16(es, bx + 12), st.rd16(es, bx + 14)
        pos = (di + boff) & M16
        for k in range(cx):
            st.wr8(bseg, pos + k, st.rd8(src, si + k))
        si = (si + cx) & M16
        di = (pos + cx - boff) & M16
        st.wr16(es, bx + 8, di)
        regs.update(ax=ax, si=si, cx=0, di=di)
        if di == st.rd16(es, bx + 4):
            hit('bytes: the buffer full, flushed')
            flush(st, regs, es, bx, ('ax', 'dx', 'si'))
            ax = regs['ax']
        if ax == 0:
            return
