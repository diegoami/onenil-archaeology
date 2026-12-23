"""T495: the rule of the finance screens `1B55:38EF` (cash flow), `2DB9` (the stadium work's countdown and the key that starts a new one) and `2B43` (the stadium purchase screen) in plain Python (no machine code).

The callees that are stubs in the machine-code run are events `(name, words)` (the words, top of the stack first) with scripted answers and effects (`values[name]`: `ax`, `dx`, `ptr`: a byte written where the call's far-pointer argument points, `ss`/`ds`: bytes written at absolute offsets).
The state: `ds` ({address: bytes}), `game`, `fin` (the finance records, 0x5E bytes a manager, manager `m` at `0x5E (m - 1)`), `fill`, `frame` ({absolute stack offset: bytes}).
"""
BP_WORK = 0xFFE8                      # 2DB9's bp in the harness
BP_STADIUM = 0xFFEA                   # 2B43's bp (near call, one word)
CS = 0x1B55
M32 = 0xFFFFFFFF


class Run:
    def __init__(self, state, values):
        self.ds = {}
        for a, raw in state['ds'].items():
            for k, b in enumerate(raw):
                self.ds[a + k] = b
        self.game = state['game']
        self.fin = bytearray(state['fin'])
        self.fill = state['fill']
        self.segs = state['segs']
        self.stack = {}
        for a, raw in state.get('frame', {}).items():
            for k, b in enumerate(raw):
                self.stack[a + k] = b
        self.v = {k: list(x) for k, x in values.items()}
        self.events = []

    def call(self, name, *words):
        self.events.append((name, tuple(w & 0xFFFF for w in words)))
        if len(self.events) > 50000:                 # a mutant that never stops
            raise RuntimeError('too many calls')
        fx = self.v[name].pop(0) if self.v.get(name) else {}
        for at, b in fx.get('ss', {}).items():
            self.stack[at] = b
        for a, b in fx.get('ds', {}).items():
            self.ds[a] = b
        if 'ptr' in fx:
            self.stack[words[1]] = fx['ptr']
        return fx

    def ax(self, name, *words):
        return self.call(name, *words)['ax']

    def long(self, name, *words):
        """a call answering dx:ax"""
        fx = self.call(name, *words)
        return fx['dx'] << 16 | fx['ax']

    def sb(self, off):
        return self.stack.get(off, self.fill)

    def rec(self, m, off):
        return self.fin[0x5E * (m - 1) + off]

    def recw(self, m, off):
        return self.rec(m, off) | self.rec(m, off + 1) << 8

    def recd(self, m, off):
        return self.recw(m, off) | self.recw(m, off + 2) << 16

    def put_rec(self, m, off, v, n):
        for k in range(n):
            self.fin[0x5E * (m - 1) + off + k] = (v >> (8 * k)) & 0xFF

    def dsw(self, a):
        return self.ds[a] | self.ds[a + 1] << 8


def neg32(v):
    return (-v) & M32


def signed32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def cash_flow(r):
    """38EF"""
    m = r.game[4]
    club = r.ds[0xDCB9 + m]
    if club == 0:
        return
    r.call('text', 0xDD5C, r.segs['ds'], 0x7CC4, r.segs['ds'])
    r.call('club_name', 0x15, 2, club)
    r.ds[0xDD64], r.ds[0xDD65] = 0x70, 0
    for row, off in ((6, 0x1E), (8, 0x26), (0xA, 6), (0xC, 0xA), (0xE, 0x2E), (0x10, 0xE), (0x12, 0x12), (0x14, 0x56)):
        v = r.recd(m, off)
        r.call('number', 0x26, row, v & 0xFFFF, v >> 16, r.dsw(0xDD64))
    r.ds[0xDD64], r.ds[0xDD65] = 0x40, 0
    for row, off in ((4, 0x4A), (6, 0x4E), (8, 4), (0xA, 0x46), (0xC, 0x36), (0xE, 0x3E), (0x10, 0x42), (0x12, 0x16), (0x14, 0x5A)):
        v = r.recw(m, 4) if off == 4 else r.recd(m, off)
        r.call('number', 0x4F, row, v & 0xFFFF, v >> 16, r.dsw(0xDD64))
    r.ds[0xDD64], r.ds[0xDD65] = 0x50, 0
    ov = r.long('overdraft', club)
    r.call('number', 0x4F, 0x17, ov & 0xFFFF, ov >> 16, r.dsw(0xDD64))
    v = r.recd(m, 0x52)
    r.call('number', 0x26, 0x17, v & 0xFFFF, v >> 16, r.dsw(0xDD64))
    r.call('blit', 0xFA0, r.dsw(0xDD58), r.dsw(0xDD5A), r.dsw(0xDD5C), r.dsw(0xDD5E))
    r.call('getkey')
    r.call('handler', m)


def work(r, m):
    """2DB9(m)"""
    club = r.ds[0xDCB9 + m]
    if club == 0:
        return
    r.call('begin')
    bp = BP_WORK
    if r.recw(m, 2) > 0:
        r.put_rec(m, 2, (r.recw(m, 2) - 1) & 0xFFFF, 2)
        if r.recw(m, 2) == 0:
            r.call('notice', bp, 0x32DA, r.segs['ds'])
            r.call('f0d94', 2, bp - 0x28, r.segs['ss'])
            r.call('f0795')
            r.ds[0xD9E5 + club] = (r.ds[0xD9E5 + club] + r.rec(m, 0)) & 0xFF
            r.put_rec(m, 0, 0, 2)
        elif r.ds[0xDE88] == 0xD:
            r.call('f0b53', 0x2D49, CS, bp - 0x208, r.segs['ss'])
            r.call('f07c9', r.recw(m, 2), 0, bp - 0x108, r.segs['ss'])
            r.call('f0bd2')
            r.call('f0bd2')
            r.call('f0702')
    elif r.ds[0xDE88] == 0xD:
        if not r.ax('ask', 0x2D6F, CS, int(r.ds[0xD9E5 + club] >= 0x96)) & 0xFF:
            ov = r.long('overdraft', club)
            neg = neg32(ov)
            c = r.long('cash', m, neg & 0xFFFF, neg >> 16)
            x = (c - 0x7A120) & M32
            ok = int(signed32(x) <= signed32(neg))
            if not r.ax('ask', 0x2D9D, CS, ok) & 0xFF:
                r.call('stadium', bp)
    r.call('end')


def stadium(r, frame):
    """2B43(frame): the number of stands to buy"""
    bp = BP_STADIUM
    m = r.sb(frame + 6) | r.sb(frame + 7) << 8
    club = r.ds[0xDCB9 + m]
    count = (0x96 - r.ds[0xD9E5 + club]) & 0xFF
    while True:
        ov = r.long('overdraft', club)
        neg = neg32(ov)
        c = r.long('cash', m, neg & 0xFFFF, neg >> 16)
        s = (c + neg32(count) * 500000) & M32
        if signed32(s) < signed32(neg):
            count = (count - 1) & M32
        else:
            break
    limit = count & 0xFF
    count = 1
    while True:
        cur = count & 0xFF
        r.stack[bp - 6] = cur
        r.call('text', 0xDD5C, r.segs['ds'], 0x331E, r.segs['ds'])
        v = (count * 1000) & M32
        r.call('format', v & 0xFFFF, v >> 16)
        r.call('message', 0xDD5C, r.segs['ds'], 0x10, 0x19, bp - 0x10A, r.segs['ss'], 0xB)
        v = (count * 500000) & M32
        r.call('format', v & 0xFFFF, v >> 16)
        r.call('f039d', 0xDD5C, r.segs['ds'], 0x2A, 0x19, bp - 0x10A, r.segs['ss'])
        r.call('blit', 0xA0, (r.dsw(0xDD58) + 0xF00) & 0xFFFF, r.dsw(0xDD5A), (r.dsw(0xDD5C) + 0xF00) & 0xFFFF, r.dsw(0xDD5E))
        r.call('getkey')
        key = r.ds[0xDE88]
        if key == 5:
            r.ds[0xDE88] = 6
        elif key == 6:
            r.ds[0xDE88] = 5
        r.call('cursor', limit, bp - 6, r.segs['ss'], r.ds[0xDE88])
        count = r.sb(bp - 6)
        if r.ds[0xDE88] == 1:
            return
        if r.ds[0xDE88] == 2:
            r.call('f0702', 0x2B1A, CS)
            r.put_rec(m, 0, count, 2)
            cost = (count * 500000) & M32
            r.put_rec(m, 0x52, (r.recd(m, 0x52) - cost) & M32, 4)
            r.put_rec(m, 0x46, (r.recd(m, 0x46) + cost) & M32, 4)
            r.put_rec(m, 0x5A, (r.recd(m, 0x5A) + cost) & M32, 4)
            r.put_rec(m, 2, 0x1D, 2)
            return
