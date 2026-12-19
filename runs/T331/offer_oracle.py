"""T331: the producers and the consumer of the offers for a human club's players, run as machine code (T256's method: rebuilt from the committed listings, Unicorn, 16-bit real mode).

`01EF:0000(list, bp)` the weekly pass over a human squad list, `01EF:01B2` the week's list builder (its human managers' block; the computer clubs' loop is emptied by the state) and `06E8:3A1D` the pass over the
list that calls `06E8:36EA` for a human club's player. What draws, asks, or is another finding's is stubbed by a `ret`/`retf n` over its first bytes and watched by a code hook: the call and its arguments are
recorded as an event and the stub's return value comes from the state's `values`. The state is written into memory from a dict (see `LAYOUT`, `VARS`).
"""
import importlib.util
import sys
from pathlib import Path

import unicorn
from unicorn import x86_const as X

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


T256 = _load('t331_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SENT_SEG, SENT_HOLE = 0xF000, 0xF000
MAXPID = 700
LAYOUT = {      # name: (pointer address in DS, segment, offset, size)
    'p8': (0xD7BA, 0x5C00, 0x0070, 8 * (MAXPID + 1)),
    'p15': (0xD7BE, 0x6800, 0x0080, 15 * (MAXPID + 1)),
    'clubs': (0xD7C2, 0x5000, 0x0020, 176 * 62),
    'game': (0xD7D2, 0x4000, 0x0010, 0x40 + 0x28 * 3),
}
ALL_PARTS = {0x1B55: 12, 0x24BC: 4, 0x232A: 2, 0x26C9: 3, 0x01EF: 7, 0x06E8: 6, 0x0AB9: 22}
STUBS = {       # name: (segment, offset, the return instruction, number of argument words, 'near' when the routine is called near)
    'append': (0x1B55, 0x453D, b'\xca\x02\x00', 1, False),         # 453D(pid): append to the week's list
    'notice': (0x06E8, 0x3082, b'\xca\x0a\x00', 5, False),         # 3082(pid, ptr, ptr): the contract notice; AL = the answer
    'young': (0x06E8, 0x3B6B, b'\xca\x02\x00', 1, False),          # 3B6B(pid): AL
    'release': (0x1B55, 0x67BD, b'\xca\x06\x00', 3, False),        # 67BD(list ptr, slot)
    'renew': (0x0AB9, 0xC0A3, b'\xca\x06\x00', 3, False),          # C0A3(pid, 0, 0): AL
    'offer': (0x06E8, 0x36EA, b'\xc2\x04\x00', 2, True),           # 36EA(pid, bp): near
    'buyer': (0x06E8, 0x2BA1, b'\xc2\x02\x00', 1, True),           # 2BA1(pid): AX = the buyer club or 0
    'enter6447': (0x1B55, 0x6447, b'\xca\x0a\x00', 5, False),
    'arrive': (0x06E8, 0x3576, b'\xc2\x04\x00', 2, True),
    'leave': (0x06E8, 0x2DC6, b'\xca\x04\x00', 2, False),          # called near through `push cs`: a far-style return
    'flush': (0x26C9, 0x0A12, b'\xca\x0a\x00', 5, False),
    'key': (0x232A, 0x099B, b'\xcb', 0, False),
    'squadcall': (0x01EF, 0x0000, b'\xc2\x06\x00', 3, True),      # 0000(list seg, list off, bp): near
}
_IMAGE = {}


def image():
    if not _IMAGE:
        for seg, n in ALL_PARTS.items():
            _IMAGE.update(T256.listing_bytes(seg, [f'seg_{seg:04X}_{i:02d}.asm' for i in range(1, n + 1)]))
    return _IMAGE


class Runner:
    def __init__(self, stubs):
        self.stubs = list(stubs)
        self.runs = []
        for a in sorted(image()):
            if self.runs and self.runs[-1][0] + len(self.runs[-1][1]) == a:
                self.runs[-1][1].append(image()[a])
            else:
                self.runs.append((a, bytearray([image()[a]])))
        self.uc = self._build()

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        uc.mem_write(SENT_SEG * 16, b'\xf4')
        self.at = {}
        for name in self.stubs:
            seg, off, code, _, _ = STUBS[name]
            uc.mem_write(seg * 16 + off, code)
            self.at[seg * 16 + off] = name
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        return uc

    def _hook(self, uc, address, size, user):
        name = self.at.get(address)
        if name is None:
            return
        seg, off, code, n, near = STUBS[name]
        base = SS_SEG * 16 + uc.reg_read(X.UC_X86_REG_SP) + (2 if near else 4)
        words = tuple(int.from_bytes(uc.mem_read(base + 2 * k, 2), 'little') for k in range(n))
        self.events.append((name, words))                 # the words above the return address, the top of the stack first
        if name in ('offer', 'arrive'):                  # a later routine raises the caller's notice flag `[bp - 0xe]` (`06E8:346F`: `inc`)
            queue = self.values.get('flag')
            if queue:
                at = SS_SEG * 16 + words[0] - 0xE
                old = int.from_bytes(uc.mem_read(at, 2), 'little')
                uc.mem_write(at, ((old + queue.pop(0)) & 0xFFFF).to_bytes(2, 'little'))
            return
        queue = self.values.get(name)
        if queue:
            uc.reg_write(X.UC_X86_REG_AX, queue.pop(0) & 0xFFFF)

    def _state(self, state):
        uc, ds = self.uc, DS_SEG * 16
        for name, (ptr, seg, off, size) in LAYOUT.items():
            uc.mem_write(ds + ptr, off.to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
            data = bytearray(size)
            given = state.get(name, {})
            if name == 'p8':
                for pid, rec in given.items():
                    data[8 * pid:8 * pid + len(rec)] = bytes(rec)
            elif name == 'p15':
                for pid, rec in given.items():
                    data[15 * pid:15 * pid + len(rec)] = bytes(rec)
            elif name == 'clubs':
                for club, rec in given.items():
                    data[62 * (club - 1):62 * (club - 1) + len(rec)] = bytes(rec)
            else:
                data[:len(given)] = bytes(given)
            uc.mem_write(seg * 16 + off, bytes(data))
        uc.mem_write(ds + 0xDCB9, bytes(8))
        for m, club in state.get('dcb9', {}).items():
            uc.mem_write(ds + 0xDCB9 + m, bytes([club]))
        uc.mem_write(ds + 0xD142, bytes(8))
        for k, pid in state.get('d142', {}).items():
            uc.mem_write(ds + 0xD142 + 2 * k, pid.to_bytes(2, 'little'))
        uc.mem_write(ds + 0xD146, bytes(0x60))                  # the match's score table `DS:D146 + 0x28 side + 2 slot` and the sides' clubs `DS:D6E4 + 2 side`
        for (side, slot), score in state.get('scores', {}).items():
            uc.mem_write(ds + 0xD146 + 0x28 * side + 2 * slot, (score & 0xFFFF).to_bytes(2, 'little'))
        for side, club in state.get('sides', {}).items():
            uc.mem_write(ds + 0xD6E4 + 2 * side, club.to_bytes(2, 'little'))
        for k, pid in state.get('d142', {}).items():                # `DS:D142[2]` is `DS:D146`, the table's unused word of side 0 slot 0: written again after the table
            uc.mem_write(ds + 0xD142 + 2 * k, pid.to_bytes(2, 'little'))
        uc.mem_write(ds + 0xD686, len(state.get('list', ())).to_bytes(2, 'little'))      # the week's list `DS:D686` (count) and `DS:D1DA[k]`
        for k, pid in enumerate(state.get('list', ()), 1):
            uc.mem_write(ds + 0xD1DA + 2 * k, pid.to_bytes(2, 'little'))
        uc.mem_write(ds + 0xD7D6, bytes(176))                   # the computer clubs' order `DS:D7D5 + j`, j = 1 ... 176 (`DS:D7D2` ... `D7D5` is the game record's pointer)
        for j, club in state.get('order', {}).items():
            uc.mem_write(ds + 0xD7D5 + j, bytes([club]))
        uc.mem_write(ds + 0x0378, bytes(state.get('attempts', (0, 2))))        # `DS:0378[week < 5]`

    def run(self, entry, args, state, values=None, near=False, max_steps=300000):
        """`entry` (segment, offset); `args` the words pushed first to last; `near`: a near call. Returns the events, the 15-byte records, the week's list and AX."""
        uc = self.uc
        self.events = []
        self.values = {k: list(v) for k, v in (values or {}).items()}
        self._state(state)
        base = SS_SEG * 16
        uc.mem_write(base, bytes(0x10000))
        sp = 0xFFF0
        ret = [SENT_HOLE] if near else [SENT_SEG, 0]
        if near:
            uc.mem_write(entry[0] * 16 + SENT_HOLE, b'\xf4')
        for w in list(args) + ret:
            sp -= 2
            uc.mem_write(base + sp, (w & 0xFFFF).to_bytes(2, 'little'))
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, entry[0]), (X.UC_X86_REG_BP, 0x1000)):
            uc.reg_write(reg, v)
        until = entry[0] * 16 + SENT_HOLE if near else SENT_SEG * 16
        try:
            uc.emu_start(entry[0] * 16 + entry[1], until, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e), 'events': self.events}
        out = {'events': self.events, 'ax': uc.reg_read(X.UC_X86_REG_AX) & 0xFFFF}
        for name in ('p8', 'p15', 'clubs', 'game'):
            _, seg, off, size = LAYOUT[name]
            out[name] = bytes(uc.mem_read(seg * 16 + off, size))
        out['count'] = int.from_bytes(uc.mem_read(DS_SEG * 16 + 0xD686, 2), 'little')
        out['d142'] = [int.from_bytes(uc.mem_read(DS_SEG * 16 + 0xD142 + 2 * k, 2), 'little') for k in (0, 1, 2)]
        out['scores'] = bytes(uc.mem_read(DS_SEG * 16 + 0xD146, 0x60))
        return out


_CACHE = {}


def runner(*stubs):
    key = tuple(sorted(stubs))
    if key not in _CACHE:
        _CACHE[key] = Runner(key)
    return _CACHE[key]


def squad_pass(listptr, state, values=None):
    """`01EF:0000(list far pointer, bp)`: near call; the list is a far pointer (segment, offset) to 20 words."""
    r = runner('append', 'notice', 'young', 'release', 'renew')
    return r.run((0x01EF, 0x0000), [listptr[0], listptr[1], 0x2222], state, values, near=True)


def week_list(state, values=None):
    """`01EF:01B2()`: near call; `0000` and the append stubbed (the computer clubs' loop sees no club in `DS:D7D5`)."""
    r = runner('append', 'squadcall')
    return r.run((0x01EF, 0x01B2), [], state, values, near=True)


def offers(state, values=None):
    """`06E8:3A1D()`: far call; the buyer search, the offer to the human and the computer clubs' buying are stubbed."""
    r = runner('buyer', 'offer', 'enter6447', 'arrive', 'leave', 'flush', 'key')
    return r.run((0x06E8, 0x3A1D), [], state, values)


def match_best(state):
    """`0AB9:B42E()`: near call, nothing stubbed (it calls `1B55:0E7A` only)."""
    return runner().run((0x0AB9, 0xB42E), [], state, near=True)
