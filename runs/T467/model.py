"""T467: the rule of the Players screen `0AB9:CBF0` in plain Python (no machine code): the entry's reorder, the screen's key loop and the exit's recount and reorder.

Everything CBF0 calls is a stub in the machine-code run; here a call is an event `(name, words)` (the words, top of the stack first) and its scripted effect (`values[name]`: `ax`, bytes written into CBF0's frame `bp`, into the data segment `ds`,
or where the call's far-pointer argument points `ptr`) is applied as the harness does. The state: `ds` ({address: bytes}), `clubs` (62-byte records), `game` (the game record, from its offset 0x10 in the harness's segment), `fill` (the byte the
frame holds before CBF0 writes it) and the segments `segs` the harness uses.
"""
BP = 0xFFE8
CS = 0x0AB9


class Screen:
    def __init__(self, state, values):
        self.ds = {}
        for a, raw in state['ds'].items():
            for k, b in enumerate(raw):
                self.ds[a + k] = b
        self.clubs = bytearray(state['clubs'])
        self.game = bytearray(state['game'])
        self.fill = state['fill']
        self.segs = state['segs']
        self.base = state['bases']
        self.frame = {}                     # offset from bp -> byte (written)
        self.v = {k: list(x) for k, x in values.items()}
        self.events = []

    def f(self, rel):
        return self.frame.get(rel, self.fill)

    def setf(self, rel, v):
        self.frame[rel] = v & 0xFF

    def d(self, a):
        return self.ds[a & 0xFFFF]

    def dw(self, a):
        return self.ds[a] | self.ds[a + 1] << 8

    def call(self, name, *words):
        self.events.append((name, tuple(w & 0xFFFF for w in words)))
        fx = self.v[name].pop(0) if self.v.get(name) else {}
        ax = fx.get('ax')
        for rel, b in fx.get('bp', {}).items():
            self.setf(rel, b)
        for a, b in fx.get('ds', {}).items():
            self.ds[a] = b & 0xFF
        if 'ptr' in fx:
            seg, off = words[2], words[1]
            if seg == self.segs['ss']:
                self.setf(off - BP, fx['ptr'])
            else:
                self.ds[off] = fx.get('ptr_ds', fx['ptr']) & 0xFF
        return ax

    def game_at(self, off):
        return self.game[(off & 0xFFFF) - self.base['game']]

    def club_at(self, off):
        return self.clubs[(off & 0xFFFF) - self.base['clubs']]

    def club_set(self, off, v):
        self.clubs[(off & 0xFFFF) - self.base['clubs']] = v & 0xFF

    def word_at(self, seg, off):
        """a word of the club records or of the game record, by segment"""
        if seg == self.segs['clubs']:
            return self.club_at(off) | self.club_at(off + 1) << 8
        return self.game_at(off) | self.game_at(off + 1) << 8


def rec_off(club, base):
    return (base + 62 * club - 62) & 0xFFFF


def run(arg, state, values):
    s = Screen(state, values)
    cseg, gseg, dsseg = s.segs['clubs'], s.segs['game'], s.segs['ds']
    gbase = s.base['game']
    mgr = s.game_at(gbase + 4)
    club = s.d(0xDCB9 + mgr)
    rec = rec_off(club, s.base['clubs'])
    if s.d(0xD91) == 0:
        s.call('reorder', club, rec, cseg)
    s.setf(-0xA, 0)
    sel = arg & 0xFF
    s.setf(-9, sel)
    mlist = (gbase + 40 * mgr + 0x30) & 0xFFFF
    for k, v in ((-8, rec), (-6, cseg), (-4, mlist), (-2, gseg)):
        s.setf(k, v)
        s.setf(k + 1, v >> 8)
    d18 = s.d(0xD18)
    if d18:
        s.setf(-0x10, 0 if club == s.dw(0xD6E4) else 1)
        s.ds[0x37E] = 1

    def table(sel_):
        """the far pointer at `bp + 4 sel - 0xc`"""
        at = 4 * sel_ - 0xC
        return s.f(at) | s.f(at + 1) << 8, s.f(at + 2) | s.f(at + 3) << 8

    def current_word(sel_):
        off, seg = table(sel_)
        return s.word_at(seg, (off + 2 * s.d(0x37E) - 2) & 0xFFFF)
    exit_loop = False
    while True:
        off, seg = table(s.f(-9))
        s.call('list', 1, off, seg)
        if d18 == 0:
            pass
        elif s.d(0xDD56):
            s.call('message', 0xDD5C, dsseg, 1, 0x19, 0xCB6D, CS, 3)
        else:
            if s.call('rights', s.f(-0x10)) & 0xFFFF == 0:
                s.call('message', 0xDD5C, dsseg, 1, 0x19, 0xCB7C, CS, 3)
            elif s.d(0xD0BA):
                s.call('message', 0xDD5C, dsseg, 4, 0x19, 0xCB8B, CS, 3)
            elif s.d(0xD6E2) == 0:
                s.call('message', 0xDD5C, dsseg, 4, 0x19, 0xCB9D, CS, 3)
            else:
                s.call('message', 0xDD5C, dsseg, 4, 0x19, 0xCBB0, CS, 3)
                s.call('text', 0xDD5C, dsseg, 0x1CC0, dsseg)
        if d18 == 0:
            s.call('text', 0xDD5C, dsseg, 0x1D0E if s.f(-9) == 1 else 0x1648, dsseg)
        if s.f(-0xA):
            s.call('text', 0xDD5C, dsseg, 0x498C, dsseg)
            if s.f(-9) == s.f(-0xB) or d18:
                if s.d(0x37E) != s.f(-0xC):
                    c = s.f(-0xC)
                    n = (c + 1 + int(c > 0xB) + int(c > 0xE)) * 0xA0
                    p = s.dw(0xDD5C)
                    s.call('mark', 0xE, 0xFF8F, (p + n - 0x2C) & 0xFFFF, s.dw(0xDD5E))
        if s.f(-9) == 2:
            s.call('text', 0xDD5C, dsseg, 0x1D24, dsseg)
        s.call('blit', 0xFA0, s.dw(0xDD58), s.dw(0xDD5A), s.dw(0xDD5C), s.dw(0xDD5E))
        s.call('getkey')
        key = s.d(0xDE88)
        exit_loop = key == 1 and s.f(-0xA) == 0
        if s.f(-0xA) and key == 1:
            s.setf(-0xA, 0)
        if key == 0x72:
            s.call('details', 1, current_word(s.f(-9)))
        elif key == 0x52:
            s.call('details', 0, current_word(s.f(-9)))
        else:
            cls = s.call('class', key) & 0xFF
            if cls == 2:
                if d18 == 0:
                    s.call('page', BP)
                else:
                    done = False
                    if s.d(0xD0BA) and s.call('rights', s.f(-0x10)) & 0xFFFF:
                        s.call('market', BP)
                        done = True
                    if not done:
                        if s.d(0xD6E2) == 0 and s.call('rights', s.f(-0x10)) & 0xFFFF:
                            s.ds[0xD6E2] = 1
                        else:
                            s.ds[0xD6E2] = 0
            elif cls in (7, 8):
                if d18 == 0:
                    s.call('cursor', 2, BP - 9, s.segs['ss'])
            elif cls == 0x20:
                w = current_word(s.f(-9))
                if w:
                    s.call('player', BP, w)
            elif cls == 0x43:
                s.call('view', current_word(s.f(-9)))
            elif cls == 0x54:
                w = current_word(s.f(-9))
                if w:
                    s.call('trade', s.d(0x37E), w)
            elif cls == 0x48:
                if s.call('ask', 0xCBC5, CS, d18) & 0xFF == 0:
                    s.setf(-9, 2)
                    s.call('history', club, mgr)
                    if s.dw(0xD684):
                        s.call('help')
            elif cls == 0x46:
                if d18 == 0 and current_word(s.f(-9)):
                    s.call('fixture', s.d(0x37E), *table(s.f(-9)))
            elif cls == 0x53:
                s.call('sell', current_word(s.f(-9)))
            elif cls == 0x55:
                s.call('sorting', current_word(s.f(-9)))
            elif cls == 0x4E:
                s.call('name', 0, 0, current_word(s.f(-9)))
            elif cls == 0xD:
                s.ds[0x9A2A] = 1 if s.d(0x9A2A) == 0 else 0
            elif d18:
                s.call('cursor', s.call('last'), 0x37E, dsseg)
            else:
                s.call('cursor', 0x14, 0x37E, dsseg)
        if exit_loop:
            break
    rec = rec_off(club, s.base['clubs'])
    s.club_set(rec + 0x32, 0)
    for k in range(1, 0x15):
        if s.club_at(rec + 2 * k - 2) | s.club_at(rec + 2 * k - 1):
            s.club_set(rec + 0x32, s.club_at(rec + 0x32) + 1)
    for k in range(1, 0x15):
        o = (gbase + 40 * mgr + 2 * k + 0x2E) & 0xFFFF
        if s.game_at(o) | s.game_at(o + 1):
            s.club_set(rec + 0x32, s.club_at(rec + 0x32) + 1)
    s.call('reorder', club, mlist, gseg)
    return s
