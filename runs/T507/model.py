"""T507: the rules of the 26C9 runtime routines `07A5 07E5 0806 0821 082F 083D 0878 08A4 08FA 092C 097D 09BE 09D3 09E8 0A03` (text-file line and string I/O, the flush calls, the command line, the DOS directory calls) in plain Python, run on the same memory as the machine code.

The buffer drivers `06A1`, `06FF` and `074E` (T503) run for real in the machine; their rules are restated here as helpers (with the callbacks `07C3` and `0860`, which are part of `07A5` and `083D`).
"""
M16 = 0xFFFF
DS, S1, S2, S3, SS = 0x2864, 0x4000, 0x5000, 0x6000, 0x9000
FMINPUT, FMOUTPUT = 0xD7B1, 0xD7B2
PSPSEG, IORESULT, CRLF = 0xA516, 0xA51A, 0xA52E
HIT = {}


def hit(name):
    HIT[name] = HIT.get(name, 0) + 1


class Fail(Exception):
    pass


class State:
    def __init__(self, ds, segs, script=None):
        self.mem = {DS: bytearray(ds), S1: bytearray(segs[0]), S2: bytearray(segs[1]), S3: bytearray(segs[2]), SS: bytearray(segs[3])}
        self.script = {k: list(v) for k, v in (script or {}).items()}
        self.events = []
        self.steps = 0

    def region(self, seg, off):
        for base in (S1, S2, S3, SS, DS):
            if seg == base:                  # every pointer of the cases is formed on a region's own segment
                return base, off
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
            for base in (DS, S1, S2, S3, SS):
                if 0 <= a - base * 16 < 0x10000:
                    for i, b in enumerate(raw):
                        self.mem[base][a - base * 16 + i] = b
                    break
        return fx

    def asciiz(self, seg, off):
        out = bytearray()
        while True:
            b = self.rd8(seg, off + len(out))
            if b == 0:
                return bytes(out)
            out.append(b)


def guard(st):
    st.steps += 1
    if st.steps > 400:
        raise Fail('loop')


def call_flush(st, es, bx, kind):
    """`0821` (the file's in/out function, +0x14) and `082F` (its flush function, +0x18): the handler is called with the file; an answer other than 0 is the IOResult."""
    st.events.append((kind, {'es': es, 'bx': bx}))
    r = {}
    st.effect(kind, r)
    if r['ax']:
        st.wr16(DS, IORESULT, r['ax'])
    guard(st)


def flush_io(st, regs):
    call_flush(st, regs['es'], regs['bx'], 'handler')


def flush_fn(st, regs):
    call_flush(st, regs['es'], regs['bx'], 'flushfn')


# ---- the buffer drivers (T503), with the callbacks of 07A5 and 083D ------------------------------------------------------------------------------------------------------

def cb_skip_line(st, regs, ds, si, end, entry):
    """`07C3` (and its continuation `07D8`): skip to the end of the line: a CR takes a following LF with it, a Ctrl-Z is left unread; at the end of the buffer ask for more"""
    while True:
        if entry == 0x7C3:
            al = st.rd8(ds, si)
            si = si + 1 & M16
            if al == 0x0D:
                if si == end:
                    return 0x7D8, si
                if st.rd8(ds, si) == 0x0A:
                    return 0, si + 1 & M16
                return 0, si
            if al == 0x1A:
                return 0, si - 1 & M16
            if si == end:
                return 0x7C3, si
            continue
        if entry != 0x7D8:
            raise Fail(f'no scan routine at {entry:04X}')
        al = st.rd8(ds, si)
        if al == 0x0A:
            return 0, si + 1 & M16
        return 0, si


def cb_read_string(st, regs, ds, si, end, entry):
    """`0860`: copy characters to ES:DI (ES = DX at the call) up to a CR or Ctrl-Z (left unread), CX characters at most, asking for more at the end of the buffer"""
    if entry != 0x860:
        raise Fail(f'no scan routine at {entry:04X}')
    es = regs['dx']
    while True:
        al = st.rd8(ds, si)
        si = si + 1 & M16
        if al in (0x0D, 0x1A):
            return 0, si - 1 & M16
        st.wr8(es, regs['di'], al)
        regs['di'] = regs['di'] + 1 & M16
        regs['cx'] = regs['cx'] - 1 & M16
        if regs['cx'] != 0 and si != end:
            continue
        if regs['cx'] == 0:
            return 0, si
        return 0x860, si


def read_loop(st, regs, cb, entry):
    """`06A1`: returns ZF (set only when the scan ended normally)"""
    if st.rd16(DS, IORESULT):
        return False
    es, bx = regs['es'], regs['bx']
    if st.rd16(es, bx + 2) != FMINPUT:
        hit('read: not an input file, error 0x68')
        st.wr16(DS, IORESULT, 0x68)
        return False
    si = st.rd16(es, bx + 8)
    refill = si == st.rd16(es, bx + 10)
    while True:
        if refill:
            hit('read: refilled')
            flush_io(st, {'es': es, 'bx': bx})
            si = st.rd16(es, bx + 8)
            if si == st.rd16(es, bx + 10):
                return True
        boff, bseg = st.rd16(es, bx + 12), st.rd16(es, bx + 14)
        end = st.rd16(es, bx + 10) + boff & M16
        ax, si_abs = cb(st, regs, bseg, si + boff & M16, end, entry)
        si = si_abs - boff & M16
        st.wr16(es, bx + 8, si)
        if ax == 0:
            hit('read: the scan ended')
            return True
        hit('read: the scan asked for more')
        entry = ax
        refill = True


def write_spaces(st, regs):
    """`06FF`: ZF set at a normal end"""
    if st.rd16(DS, IORESULT):
        return False
    es, bx = regs['es'], regs['bx']
    if st.rd16(es, bx + 2) != FMOUTPUT:
        hit('spaces: not an output file, error 0x69')
        st.wr16(DS, IORESULT, 0x69)
        return False
    dx = regs['dx']
    while True:
        cx = st.rd16(es, bx + 4) - st.rd16(es, bx + 8) & M16
        di = st.rd16(es, bx + 8)
        cx = min(cx, dx)
        dx -= cx
        boff, bseg = st.rd16(es, bx + 12), st.rd16(es, bx + 14)
        pos = di + boff & M16
        for k in range(cx):
            st.wr8(bseg, pos + k, 0x20)
        di = pos + cx - boff & M16
        st.wr16(es, bx + 8, di)
        if di == st.rd16(es, bx + 4):
            hit('spaces: the buffer full, flushed')
            flush_io(st, {'es': es, 'bx': bx})
        if dx == 0:
            return True


def write_bytes(st, regs, ax, src, si):
    """`074E`: ax bytes from src:si; ZF set at a normal end"""
    if st.rd16(DS, IORESULT):
        return False
    es, bx = regs['es'], regs['bx']
    if st.rd16(es, bx + 2) != FMOUTPUT:
        hit('bytes: not an output file, error 0x69')
        st.wr16(DS, IORESULT, 0x69)
        return False
    while True:
        cx = st.rd16(es, bx + 4) - st.rd16(es, bx + 8) & M16
        di = st.rd16(es, bx + 8)
        cx = min(cx, ax)
        ax -= cx
        boff, bseg = st.rd16(es, bx + 12), st.rd16(es, bx + 14)
        pos = di + boff & M16
        for k in range(cx):
            st.wr8(bseg, pos + k, st.rd8(src, si + k))
        si = si + cx & M16
        di = pos + cx - boff & M16
        st.wr16(es, bx + 8, di)
        if di == st.rd16(es, bx + 4):
            hit('bytes: the buffer full, flushed')
            flush_io(st, {'es': es, 'bx': bx})
        if ax == 0:
            return True


# ---- the routines of this task ---------------------------------------------------------------------------------------------------------------------------------------

def read_ln(st, regs, args):
    """`07A5`: Readln(f): skip to the end of the line; when the scan ended and the file has a flush function flag (+0x1A), call it"""
    fs, fo = args
    regs.update(es=fs, bx=fo)
    if read_loop(st, regs, cb_skip_line, 0x7C3) and st.rd16(fs, fo + 0x1A):
        hit('readln: the flush function called')
        flush_fn(st, regs)


def write_ln(st, regs, args):
    """`07E5`: the end of a line: the two bytes at `DS:A52E` (CR LF) to the file; the flush function after it when the file has the flag (+0x1A) and the write ended normally"""
    fs, fo = args
    regs.update(es=fs, bx=fo)
    if write_bytes(st, regs, 2, DS, CRLF) and st.rd16(fs, fo + 0x1A):
        hit('writeln: the flush function called')
        flush_fn(st, regs)


def flush_dev(st, regs, args):
    """`0806`: the flush function when the file has the flag (+0x1A) and no I/O error is set"""
    fs, fo = args
    regs.update(es=fs, bx=fo)
    if st.rd16(fs, fo + 0x1A) and st.rd16(DS, IORESULT) == 0:
        hit('flush: called')
        flush_fn(st, regs)


def read_string(st, regs, args):
    """`083D`: the characters of the line up to CR or Ctrl-Z (at most the given count) as a Pascal string at the destination; the length byte is the number stored"""
    ffs, ffo, dseg, doff, count = args
    regs.update(es=ffs, bx=ffo, cx=count, di=doff + 1 & M16, dx=dseg)
    read_loop(st, regs, cb_read_string, 0x860)
    st.wr8(dseg, doff, regs['di'] - doff - 1)


def write_string(st, regs, args):
    """`0878`: Write(f, s: width): the string's bytes, preceded by spaces when the width is larger than its length (a signed compare)"""
    fs, fo, sseg, soff, width = args
    n = st.rd8(sseg, soff)
    regs.update(es=fs, bx=fo)
    signed = (width ^ 0x8000) - 0x8000
    if signed - n > 0:
        hit('writestr: padded')
        regs['dx'] = signed - n
        write_spaces(st, regs)
    if n:
        write_bytes(st, regs, n, sseg, soff + 1 & M16)


def command_words(st, psp, regs_dx):
    """`08FA`: the words of the command tail at PSP:0x80 (the length byte, then the text): returns (count found, start offset of the last word looked at, its length, the registers left)"""
    cl = st.rd8(psp, 0x80)
    di = 0x81
    bx = 0
    dx = regs_dx
    si = di
    while True:
        while cl and st.rd8(psp, di) <= 0x20:
            di += 1
            cl -= 1
        si = di
        while cl and st.rd8(psp, di) > 0x20:
            di += 1
            cl -= 1
        ax = di - si
        if ax == 0:
            return bx, si, ax, dx
        bx += 1
        dx = dx - 1 & M16
        if dx == 0:
            return bx, si, ax, dx
        guard(st)


def param_str(st, regs, args):
    """`08A4`: ParamStr(n, var s): n > 0: the n-th word of the command tail; n = 0 (DOS 3 and later): the program's name from the environment block; DOS before 3: an empty string"""
    dseg, doff, n = args
    psp = st.rd16(DS, PSPSEG)
    if n:
        hit('paramstr: a word of the command tail')
        bx, si, ax, dx = command_words(st, psp, n)
        src_seg, src, length, count = psp, si, ax & 0xFF, ax
    else:
        st.events.append(('int21', {'ah': 0x30}))
        r = {}
        st.effect('int21', r)
        if (r['ax'] & 0xFF) < 3:
            hit('paramstr: DOS before 3')
            st.wr8(dseg, doff, 0)
            return
        hit('paramstr: the program name')
        env = st.rd16(psp, 0x2C)
        di = 0
        while st.rd8(env, di) != 0:
            while st.rd8(env, di) != 0:
                di += 1
            di += 1
        di += 3
        si = di
        cx = 0x100
        while True:
            c = st.rd8(env, di)
            di += 1
            cx -= 1
            if c == 0 or cx == 0:
                break
        length = ~cx & 0xFF
        src_seg, src, count = env, si, length
    st.wr8(dseg, doff, length)
    for k in range(count):
        st.wr8(dseg, doff + 1 + k, st.rd8(src_seg, src + k))


def get_dir(st, regs, args):
    """`092C`: GetDir(drive, var s): the drive letter, `:\\` and the DOS current directory (function 47h; empty after a failure) as a Pascal string, at most the given count of characters"""
    drive, dseg, doff, count = args
    bp = regs['bp']
    buf = bp - 0x80
    d = drive & 0xFF
    if d == 0:
        hit('getdir: the current drive')
        st.events.append(('int21', {'ah': 0x19}))
        r = {}
        st.effect('int21', r)
        d = (r['ax'] + 1) & 0xFF
    st.wr8(SS, buf, d + 0x40 & 0xFF)
    st.wr8(SS, buf + 1, 0x3A)
    st.wr8(SS, buf + 2, 0x5C)
    st.events.append(('int21', {'ah': 0x47, 'dl': d}))
    r = {}
    fx = st.effect('int21', r)
    path = bytes(fx.get('dsi', b''))
    for k, b in enumerate(path):          # (the stubbed call leaves its string in the buffer whatever the carry says; a failing DOS call would leave the buffer alone)
        st.wr8(SS, buf + 3 + k, b)
    st.wr8(SS, buf + 3 + len(path), 0)
    if fx.get('carry'):
        hit('getdir: DOS failed')
        st.wr8(SS, buf + 3, 0)
    si, bx, cx = buf, 0, count
    while True:
        al = st.rd8(SS, si)
        si += 1
        if al == 0:
            break
        bx += 1
        st.wr8(dseg, doff + bx, al)
        cx = cx - 1 & M16
        if cx == 0:
            break
    st.wr8(dseg, doff, bx & 0xFF)


def z_string(st, bp, seg, off):
    """`09E8`: the Pascal string at seg:off as a zero-ended string at SS:bp-0x80, at most 0x7F characters"""
    n = min(st.rd8(seg, off), 0x7F)
    for k in range(n):
        st.wr8(SS, bp - 0x80 + k, st.rd8(seg, off + 1 + k))
    st.wr8(SS, bp - 0x80 + n, 0)


def dos_call(st, bp, ah):
    """`0A03`: the DOS function AH with DS:DX the zero-ended string at SS:bp-0x80; the carry is an I/O error (AX)"""
    s = st.asciiz(SS, bp - 0x80)
    st.events.append(('int21', {'ah': ah, 'str': s}))
    r = {}
    fx = st.effect('int21', r)
    if fx.get('carry'):
        hit('dos: error')
        st.wr16(DS, IORESULT, r['ax'])


def mk_dir(st, regs, args):
    z_string(st, regs['bp'], args[0], args[1])
    dos_call(st, regs['bp'], 0x39)


def rm_dir(st, regs, args):
    z_string(st, regs['bp'], args[0], args[1])
    dos_call(st, regs['bp'], 0x3A)


def ch_dir(st, regs, args):
    """`097D`: ChDir(path): an empty path does nothing; `X:` selects the drive (function 0Eh) and a different drive afterwards (function 19h) is I/O error 15; `X:` alone ends there; a longer path is function 3Bh"""
    bp = regs['bp']
    z_string(st, bp, args[0], args[1])
    first, second, third = st.rd8(SS, bp - 0x80), st.rd8(SS, bp - 0x7F), st.rd8(SS, bp - 0x7E)
    if first == 0:
        hit('chdir: empty')
        return
    if second == 0x3A:
        dl = (first & 0xDF) - 0x41 & 0xFF
        st.events.append(('int21', {'ah': 0x0E, 'dl': dl}))
        st.effect('int21', {})
        st.events.append(('int21', {'ah': 0x19}))
        r = {}
        st.effect('int21', r)
        if r['ax'] & 0xFF != dl:
            hit('chdir: the drive is not selected, error 15')
            st.wr16(DS, IORESULT, 0x0F)
            return
        if third == 0:
            hit('chdir: a drive only')
            return
    dos_call(st, bp, 0x3B)
