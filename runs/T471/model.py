"""T471: the rule of the new game's main menu loop `0006:1B52`, the page-keys screen `0006:0F7B` and the key upper-caser `26C9:1986` in plain Python (no machine code).

Everything the first two call (except `26C9:1986`) is a stub in the machine-code run; here a call is an event `(name, words)` (the words, top of the stack first) and its scripted effect (`values[name]`: `ax`, bytes written into the routine's frame
`bp`, into the data segment `ds`, where the call's far-pointer argument points `ptr`, or `halt`: the run ends) is applied as the harness does. The state: `ds` ({address: bytes}), `game` (the game record from its offset in the harness's segment),
`table` (the table at `DS:DCE2`), `fill` (the byte the frame holds before the routine writes it), `segs`, `bases`.
"""
CS6 = 0x0006
BP_MENU = 0xFFEA       # 1B52's bp in the harness (far call, no arguments, `enter 0x106`)
BP_PAGES = 0xFFEC      # 0F7B's bp (near call, no arguments)


class Halt(Exception):
    pass


class Run:
    def __init__(self, state, values, bp):
        self.ds = {}
        for a, raw in state['ds'].items():
            for k, b in enumerate(raw):
                self.ds[a + k] = b
        self.game = bytearray(state['game'])
        self.table = state['table']
        self.fill = state['fill']
        self.segs = state['segs']
        self.base = state['bases']
        self.bp = bp
        self.frame = {}
        self.v = {k: list(x) for k, x in values.items()}
        self.events = []

    def f(self, rel):
        return self.frame.get(rel, self.fill)

    def frame_word(self, rel):
        return self.f(rel) | self.f(rel + 1) << 8

    def setf(self, rel, v):
        self.frame[rel] = v & 0xFF

    def d(self, a):
        return self.ds[a]

    def call(self, name, *words):
        self.events.append((name, tuple(w & 0xFFFF for w in words)))
        fx = self.v[name].pop(0) if self.v.get(name) else {}
        for rel, b in fx.get('bp', {}).items():
            self.setf(rel, b)
        for a, b in fx.get('ds', {}).items():
            self.ds[a] = b & 0xFF
        if 'ptr' in fx:
            seg, off = words[2], words[1]
            assert seg == self.segs['ss']
            self.setf(off - self.bp, fx['ptr'])
        if fx.get('halt'):
            raise Halt()
        return fx.get('ax')

    def g(self, k):
        return self.game[k]

    def table_word(self, off):
        i = (off & 0xFFFF) - self.base['table']
        return self.table[i] | self.table[i + 1] << 8 if i >= 0 else 0


def upper(key):
    """26C9:1986"""
    key &= 0xFF
    return key - 0x20 if 0x61 <= key <= 0x7A else key


def pages(state, values):
    """0F7B: the first and last non-empty rows of the manager's block of 18-byte rows, then the page keys."""
    r = Run(state, values, BP_PAGES)
    ds_seg, ss_seg = r.segs['ds'], r.segs['ss']
    mgr = r.g(4)
    biggest = 0
    for i in range(1, 0x1F5):
        if r.table_word(r.base['table'] + mgr * 0x233A + i * 0x12 - 0x232B):
            biggest = i
    cur = 1
    r.setf(-2, biggest)
    r.setf(-1, biggest >> 8)
    last = (biggest - 6) & 0xFFFF
    hi = 0xFFFF if last & 0x8000 else 0

    def signed(v):
        return v - 0x10000 if v & 0x8000 else v

    def row():
        return r.call('row', last, hi, 1, 0) & 0xFFFF
    r.setf(-4, cur)
    r.setf(-3, cur >> 8)
    try:
        while True:
            r.call('page', BP_PAGES)
            r.call('blit', 0xFA0, r.ds[0xDD58] | r.ds[0xDD59] << 8, r.ds[0xDD5A] | r.ds[0xDD5B] << 8, r.ds[0xDD5C] | r.ds[0xDD5D] << 8, r.ds[0xDD5E] | r.ds[0xDD5F] << 8)
            r.call('getkey')
            key = r.d(0xDE88)
            cur = r.f(-4) | r.f(-3) << 8
            if key == 0xB:
                cur = cur - 7 if signed(cur) > 7 else 1
            elif key == 0xC:
                if signed((cur + 7) & 0xFFFF) >= signed(last):
                    cur = row()
                else:
                    cur = (cur + 7) & 0xFFFF
            elif key == 9:
                cur = 1
            elif key == 0xA:
                cur = row()
            elif key == 2:
                r.call('screen', 3)
            else:
                a = row()
                r.call('cursor', a, BP_PAGES - 4, ss_seg)
                cur = r.f(-4) | r.f(-3) << 8
            r.setf(-4, cur)
            r.setf(-3, cur >> 8)
            if r.d(0xDE88) == 1:
                break
        r.ds[0xDE88] = 0
    except Halt:
        pass
    return r


def menu(state, values):
    """1B52"""
    r = Run(state, values, BP_MENU)
    dsseg, ssseg = r.segs['ds'], r.segs['ss']
    CS = CS6
    try:
        while True:
            r.call('text', 0xDD5C, dsseg, 0x45E6, dsseg)
            r.call('text', 0xDD5C, dsseg, 0x4342, dsseg)
            if r.g(3) == 1:
                r.call('text', 0xDD5C, dsseg, 0x5A28, dsseg)
            elif r.g(4) == 1:
                r.call('text', 0xDD5C, dsseg, 0x5A4E, dsseg)
            else:
                r.call('text', 0xDD5C, dsseg, 0x59EE, dsseg)
            r.call('format', BP_MENU - 0x106, ssseg, 0xB)
            r.call('message', 0xDD5C, dsseg, 0x47, 2, BP_MENU - 0x106, ssseg, 0xB)
            r.call('mark', 0x14, 0x3B, r.d(0xE0) + 4)
            r.call('header')
            club = r.d(0xDCB9 + r.g(4))
            if club == 0:
                r.call('blank')
            else:
                r.call('club', 1, club)
            r.call('text', 0xDD5C, dsseg, 0x145E if r.d(0xDCB9 + r.g(4)) == 0 else 0x132E, dsseg)
            r.call('menu', 0x12, 0xE0, dsseg)
            if r.d(0xDE88) == 0x20:
                r.ds[0xE0] = 3
                r.ds[0xDE88] = 2
            if r.d(0xE0) == 2 and r.g(4) != 2:
                r.call('unknown', r.d(0xDE88))
                continue
            key = r.d(0xDE88)
            if key == 0xD2:
                r.call('f_d2')
                continue
            if key == 0xCF:
                r.call('f_cf')
                continue
            if key == 0xD:
                r.call('f_0d')
                continue
            if upper(key) == 0x54 and r.d(0xDCB9 + r.g(4)) != 0:
                r.call('fines', r.d(0xDCB9 + r.g(4)))
                continue
            if key != 2:
                continue
            row = r.d(0xE0)
            club = r.d(0xDCB9 + r.g(4))
            if row == 1:
                if r.g(3) == 1 or r.g(4) == 2:
                    r.call('week')
                    if r.g(0xF4):
                        r.call('unknown', 0xFFCF)
                else:
                    r.game[4] = (r.g(4) + 1) & 0xFF
            elif row == 2:
                r.game[4] = (r.g(4) - 1) & 0xFF
                r.ds[0xE0] = 1
            elif row == 3:
                if club:
                    r.call('players', 1)
            elif row == 4:
                if club:
                    cost = r.call('cost', r.g(0) + 1, club)
                    if r.call('ask', 0x1B40, CS, cost) & 0xFF == 0:
                        r.call('screen', 4)
            elif row == 5:
                r.call('row5')
            elif row == 6:
                r.call('row6')
            elif row == 7:
                if club:
                    r.call('row7')
            elif row == 8:
                r.call('row8', 1)
            elif row == 9:
                r.call('row9', 0, r.g(0))
            elif row == 0xA:
                r.call('row10')
            elif row == 0xB:
                r.call('row11', r.g(0) + 1)
            elif row == 0xC:
                r.call('screen', 2)
            elif row == 0xD:
                r.call('row13')
            elif row == 0xE:
                r.call('row14')
            elif row == 0xF:
                r.call('row15')
            elif row == 0x10:
                r.call('screen', 5)
            elif row == 0x11:
                r.call('row17')
            elif row == 0x12:
                r.call('row18')
    except Halt:
        pass
    return r



def upper_of(key):
    return upper(key)
