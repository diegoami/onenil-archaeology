"""T466: the rules of three routines of segment 1998 (models, checked against the machine code): `00D6`, `015A` and `01E0`.

`rule(name, args, regions, tables, pointers, frame, rets, entry)` returns a dict: `value` (None: the routines give no answer), `regions` (the data segment's windows after the call), `tables`, `frame` and
`calls`: the calls to the routines outside the batch, `(stub name, the words it sees in the order pushed)` or `(stub name, AX, BX, CX, DX, SI, DI)` for a routine whose arguments are registers, and the writes
to a port, `('out', port, byte)`, in the order made. `rets` holds each stub's answers (taken in turn; none when the list is out).
"""
TOP = 0xFFF0                 # the harness's stack pointer before the arguments are pushed
SEG_RECORD = 0x3A00          # the harness's table `DS:D7D2` points at
FRAMES = {'015A': ((0xFFE6 - 2, 2),)}      # name: the stack windows the machine code is compared on ((the offset in the stack segment, its size), ...)


def frame_pointer(count):
    """`bp` inside a near routine the harness calls with `count` words pushed: the return address and the saved `bp` are below them."""
    return TOP - 2 * count - 2 - 2


class Machine:
    def __init__(self, name, args, regions, tables, pointers, frame, rets, count, near):
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.tables = {seg: bytearray(raw) for seg, raw in tables.items()}
        self.pointers = dict(pointers)
        self.windows = FRAMES.get(name, ())
        self.frame = bytearray(bytes(frame).ljust(sum(size for _, size in self.windows), b'\0'))
        self.rets = {k: list(v) for k, v in rets.items()}
        self.calls = []
        self.bp = frame_pointer(count)
        self.reg = {'bx': 0, 'cx': 0, 'si': 0, 'di': 0}      # the registers the routines carry from one call to the next (the harness starts them at 0)

    def b(self, a):
        return self.mem[a & 0xFFFF]             # a KeyError: the address is outside the windows

    def setb(self, a, v):
        self.b(a)
        self.mem[a & 0xFFFF] = v & 0xFF

    def w(self, a):
        return self.b(a) | self.b(a + 1) << 8

    def setw(self, a, v):
        self.setb(a, v)
        self.setb(a + 1, v >> 8)

    def at(self, a):
        cursor = 0
        for lo, size in self.windows:
            if lo <= a < lo + size:
                return cursor + a - lo
            cursor += size
        raise IndexError(a)

    def sb(self, a, v):
        self.frame[self.at(a)] = v & 0xFF

    def stub(self, name, *words):
        self.calls.append((name,) + words)
        script = self.rets.get(name)
        answer = script.pop(0) if script else 0
        for off, raw in (answer.get('ds', {}) if isinstance(answer, dict) else {}).items():
            for i, v in enumerate(raw):
                self.setb(off + i, v)
        return answer.get('ax', 0) if isinstance(answer, dict) else answer

    def library(self, name, ax, dx):
        """A routine of the real-number library: AX, BX, CX, DX, SI, DI are logged (BX, CX, SI, DI are the registers the routines carry), it answers AX, BX, DX (the others stay)."""
        self.calls.append((name, ax, self.reg['bx'], self.reg['cx'], dx, self.reg['si'], self.reg['di']))
        script = self.rets.get(name)
        answer = script.pop(0) if script else {}
        self.reg['bx'] = answer.get('bx', self.reg['bx'])
        return answer.get('ax', ax), answer.get('dx', dx)

    def result(self):
        return {'value': None, 'regions': {lo: bytes(self.mem[lo + i] for i in range(size)) for lo, size in self.sizes.items()}, 'calls': self.calls,
                'tables': {seg: bytes(raw) for seg, raw in self.tables.items()}, 'frame': bytes(self.frame)}


def active(m):
    """`les di, [DS:D7D2]; cmp byte es:[di + 2], 0`: the record's byte +2 is not 0."""
    return m.tables[SEG_RECORD][(m.pointers[0xD7D2] + 2) & 0xFFFF] != 0


def r00d6(m, w):
    """When the record's byte +2 is not 0: DS:D088 := `w`, then `24BC:0C58` is called until it answers non-zero (low byte) or DS:D088 is 0."""
    if active(m):
        m.setw(0xD088, w)
        while m.stub('24BC:0C58') & 0xFF == 0 and m.w(0xD088) != 0:
            pass


def r015a(m, a, b, own=True):
    """A note of the PC speaker: unless the byte DS:A2EC is not 0, `b` += the byte DS:0D5E, carried into `a` by 12 (while `b` is above 11: `a` += 1, `b` -= 12), then the real-number routines
    compute (12EC, 12DE, 12C6, 149C, 12D8, 1545, 12F8: `(11 - b)` x 0x84 ... (15 - a), the real 2 through 149C, an integer back) and the word they give is sent to the port 0x42, low byte then high byte.
    The third argument the callers push (1) is read by nothing."""
    if m.b(0xA2EC) != 0:
        return
    b = (b + m.b(0x0D5E)) & 0xFFFF
    while b > 0xB:
        a = (a + 1) & 0xFFFF
        b = (b - 0xC) & 0xFFFF
    reg = m.reg
    ax, dx = m.library('26C9:12EC', (0xB - b) & 0xFFFF, 0)
    reg['cx'], reg['si'], reg['di'] = 0x84, 0, 0x4000
    ax, dx = m.library('26C9:12DE', ax, dx)
    first = (ax, reg['bx'], dx)
    ax, dx = m.library('26C9:12EC', (0xF - a) & 0xFFFF, 0)
    reg['cx'], reg['si'], reg['di'] = first
    ax, dx = m.library('26C9:12C6', ax, dx)
    second = (ax, reg['bx'], dx)
    reg['bx'] = 0
    ax, dx = m.library('26C9:149C', 0x82, 0)
    reg['cx'], reg['si'], reg['di'] = second
    ax, dx = m.library('26C9:12D8', ax, dx)
    ax, dx = m.library('26C9:1545', ax, dx)
    ax, dx = m.library('26C9:12F8', ax, dx)
    if own:                  # the local word [bp-2] of this call (the frame of a call made by 01E0 is below the harness's window)
        m.sb(m.bp - 2, ax)
        m.sb(m.bp - 1, ax >> 8)
    m.calls.append(('out', 0x42, ax & 0xFF))
    m.calls.append(('out', 0x42, ax >> 8))


def r01e0(m, w):
    """When the record's byte +2 is not 0: `232A:0240()`, DS:D088 := `w` x the word DS:0D5C (the low word), then the notes `015A(6, 9, 1)` and `015A(6, 7, 1)` are played, and `24BC:0C58` called, until it answers
    non-zero (low byte) or DS:D088 is 0; `232A:022E()` ends."""
    if not active(m):
        return
    m.stub('232A:0240')
    m.setw(0xD088, w * m.w(0x0D5C) & 0xFFFF)
    while True:
        r015a(m, 6, 9, own=False)
        r015a(m, 6, 7, own=False)
        if m.stub('24BC:0C58') & 0xFF != 0 or m.w(0xD088) == 0:
            break
    m.stub('232A:022E')


def rule(name, args, regions, tables, pointers, frame, rets, entry):
    m = Machine(name, args, regions, tables, pointers, frame, rets, *entry)
    {'00D6': r00d6, '015A': lambda m, a, b, c: r015a(m, a, b), '01E0': r01e0}[name](m, *args)
    return m.result()
