"""T483: the rule of the domestic cups' draw helpers `06E8:0C68`, `0CD0`, `0DCC` and the European cups' draws `120B` and `1384` in plain Python (no machine code).

The callees that are stubs in the machine-code run are events `(name, words)` (the words, top of the stack first) with their scripted answers and effects (`values[name]`: `ax`, bytes written into the stack at absolute offsets `ss`).
The state: `ds` ({address: bytes}), `game`, `calendar`, `recs` and `tab` (the arrays, from the harness's offsets `bases`), `fill` (the byte the stack holds before a routine writes it) and `frame` ({absolute stack offset: bytes}).
"""
BP_EURO = 0xFFE6           # 1384's bp in the harness (far call, two words)


class Run:
    def __init__(self, state, values):
        self.ds = {}
        for a, raw in state['ds'].items():
            for k, b in enumerate(raw):
                self.ds[a + k] = b
        self.arr = {name: state[name] for name in ('game', 'calendar', 'recs', 'tab')}
        self.arr['game'] = bytearray(state['game'])
        self.base = state['bases']
        self.fill = state['fill']
        self.stack = {}
        for a, raw in state.get('frame', {}).items():
            for k, b in enumerate(raw):
                self.stack[a + k] = b
        self.v = {k: list(x) for k, x in values.items()}
        self.events = []

    def call(self, name, *words):
        self.events.append((name, tuple(w & 0xFFFF for w in words)))
        fx = self.v[name].pop(0) if self.v.get(name) else {}
        for at, b in fx.get('ss', {}).items():
            self.stack[at] = b & 0xFF
        return fx.get('ax')

    def sb(self, off):
        return self.stack.get(off, self.fill)

    def sw(self, off):
        return self.sb(off) | self.sb(off + 1) << 8

    def put_w(self, off, v):
        self.stack[off] = v & 0xFF
        self.stack[off + 1] = (v >> 8) & 0xFF

    def read(self, name, idx):
        return self.arr[name][idx] if idx >= 0 else 0

    def cal(self, club, week, k):
        return self.read('calendar', club * 0xAE + week * 3 - 0xB1 + k)

    def swap(self, a, b):
        self.ds[a], self.ds[b] = self.ds[b], self.ds[a]


def collect(r, frame, k):
    """0C68(frame, k): every club on the list whose record byte +0x38 is `k` and whose flag in the frame is clear is offered to `0C23`"""
    for i in range(1, 0xB1):
        c = r.ds[0xD7D5 + i]
        if r.read('recs', 62 * c - 62 + 0x38) == k & 0xFF and r.sb(frame + c - 0xB9) == 0:
            r.call('add', frame, c, r.sw(frame - 6) + 1)


def pick(r, outer, level):
    """0CD0(frame, level): partial shuffle of the list positions 0x51 ...: while fewer than 0x20 clubs are chosen, draw a position `0x50 + random(n)` (n from 0x60 down), offer the club at it to `0C23` when it is allowed, unflagged and its value is below `level`, and
    exchange it with the position `n + 0x50`"""
    n = 0x60
    while True:
        if r.sw(outer - 6) >= 0x20:
            return
        idx = (r.call('random', n) + 0x50) & 0xFFFF
        r.put_w(outer - 8, idx)
        skip = False
        if idx >= 0x51:
            skip = bool(r.call('allowed', r.ds[0xD4FB + idx]) & 0xFF)
        if not skip:
            c = r.ds[0xD4FB + r.sw(outer - 8)]
            if r.sb(outer + c - 0xB9) == 0:
                x = r.read('tab', c - 1)
                if r.sb(outer + x - 0x139) < level:
                    r.call('add', outer, c, r.sw(outer - 6) + 1)
        r.swap(0xD4FB + r.sw(outer - 8), 0xD4FB + n + 0x50)
        if n <= 1:
            return
        n -= 1


def domestic(r, outer, level, kind):
    """0DCC(frame, level, kind)"""
    collect(r, outer, kind)
    for a in range(outer - 0x138, outer - 0x138 + 0x80):
        r.stack[a] = 0
    pick(r, outer, level)
    if r.sw(outer - 6) < 0x20:
        pick(r, outer, 0x20)
    r.call('draw', 0, kind, 0xA, 0x20)
    for i in range(1, 0x21):
        c = r.ds[0xD4FB + i]
        if r.read('calendar', c * 0xAE - 0x93 + 2) & 0xF == 0:
            r.call('pair', 1, kind, 0xC, r.read('calendar', c * 0xAE - 0x93 + 1), c)


def groups(r, frame):
    """120B(frame): the European cup's group draw: the clubs of week 0x14's kind-6 ties that `1ADA` accepts, shuffled, eight to the groups `DS:DCA6 ...`, the fixtures of the table at `DS:0328`, then the payment"""
    for i in range(1, 9):
        r.ds[0xDCAD + i] = i
    n = 0
    for i in range(1, 0xB1):
        c = r.ds[0xD7D5 + i]
        if r.cal(c, 0x14, 1) != 0 and r.cal(c, 0x14, 0) == 6:
            if r.call('f1ada', 0x16, 0x14, c) & 0xFF:
                n += 1
                r.ds[0xDCA5 + n] = c
    k = 8
    while k > 1:
        d = r.call('random', k)
        r.swap(0xDCA5 + d, 0xDCA5 + k)
        k -= 1
    for a in range(1, 5):
        for b in range(1, 5):
            v = r.ds[0x327 + 4 * a + b]
            if v:
                wk = r.ds[0xA25B + v]
                r.call('pair', 0, 6, wk, r.ds[0xDCA5 + b], r.ds[0xDCA5 + a])
                r.call('pair', 0, 6, wk, r.ds[0xDCA5 + b + 4], r.ds[0xDCA5 + a + 4])
    for i in range(1, 9):
        r.call('f4b1c', 4, r.ds[0xDCA5 + i])


def european(r, week, kind):
    """1384(kind, week): the knockout round of the European cups (kinds 7 and 8, kind 6 in week 0x14) with the survivors' collection (stubbed here) and the second legs, or the group draw (kind 6, week 0x1B) or the final; then the screens"""
    bp = BP_EURO
    if kind == 6 and week != 0x14:
        r.call('group_draw' if week == 0x1B else 'final', bp)
    else:
        table = {0x14: (0xC, 0xA, 0x10), 0x1B: (0x16, 0x14, 8), 0x27: (0x21, 0x1B, 4), 0x30: (0x2B, 0x27, 2)}
        if week in table:
            r.call('survivors', bp, *table[week])
        if week == 0x30 and kind == 7:
            r.call('draw', 1, kind, week, r.sw(bp - 2))
        else:
            r.call('draw', 0, kind, week, r.sw(bp - 2))
        if not (week == 0x30 and kind != 8):
            for i in range(1, r.sw(bp - 2) + 1):
                c = r.ds[0xD4FB + i]
                if r.cal(c, week, 2) & 0xF == 0:
                    second = r.call('second', week)
                    r.call('pair', 1, kind, second, r.cal(c, week, 1), c)
    r.ds[0x2D6] = 1
    r.call('screen', 1, kind, r.ds[0x2D6])
    r.ds[0x2D6] = 0
    for i in range(1, r.arr['game'][3] + 1):
        r.call('f34b1', kind, week, i)
