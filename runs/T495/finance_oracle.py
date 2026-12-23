"""T495: the finance screens `1B55:38EF` (the cash-flow screen), `2DB9` (the stadium work's countdown and the key that starts a new one) and `2B43` (the stadium purchase screen), run as machine code (T256's method: rebuilt from the committed listings and the data
segment's hex, Unicorn, 16-bit real mode).

The three run for real, with the 32-bit multiplication `26C9:0A2A`; everything else they call is stubbed by a `ret`/`retf n` over the first bytes and watched by a code hook: each call is an event `(name, words)` (the words, the top of the stack first) and its effect comes
from the state's script `values[name]` (a queue of `{'ax': v, 'dx': v, 'ptr': byte, 'ss': {absolute stack offset: byte}, 'ds': {address: byte}}`).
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


T256 = _load('t495_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SENT_SEG = 0xF000
SENT_HOLE = 0x9000
NM = 4
LAYOUT = {'game': (0xD7D2, 0x4000, 0x0010, 0x40), 'fin': (0xDCC4, 0x5000, 0x0100, 0x5E * NM)}
FRAME = 0x2000
ALL_PARTS = {0x1B55: 12, 0x26C9: 3, 0x24BC: 4, 0x232A: 2}
STUBS = {       # name: (segment, offset, the return instruction, number of argument words, how it is called)
    'text': (0x232A, 0x052F, b'\xca\x08\x00', 4, 'far'),
    'club_name': (0x1B55, 0x0EE3, b'\xca\x06\x00', 3, 'farnear'),
    'number': (0x1B55, 0x101E, b'\xca\x08\x00', 4, 'farnear'),
    'overdraft': (0x1B55, 0x364E, b'\xca\x02\x00', 1, 'farnear'),
    'cash': (0x1B55, 0x3673, b'\xca\x02\x00', 3, 'farnear'),
    'blit': (0x26C9, 0x0A12, b'\xca\x0a\x00', 5, 'far'),
    'getkey': (0x232A, 0x099B, b'\xcb', 0, 'far'),
    'handler': (0x1B55, 0x2DB9, b'\xca\x02\x00', 1, 'farnear'),
    'stadium': (0x1B55, 0x2B43, b'\xc2\x02\x00', 1, 'near'),
    'begin': (0x24BC, 0x0568, b'\xcb', 0, 'far'),
    'end': (0x24BC, 0x0598, b'\xcb', 0, 'far'),
    'notice': (0x1B55, 0x2ACF, b'\xc2\x06\x00', 3, 'near'),
    'f0d94': (0x26C9, 0x0D94, b'\xca\x02\x00', 3, 'far'),
    'f0795': (0x232A, 0x0795, b'\xca\x04\x00', 0, 'far'),
    'f0b53': (0x26C9, 0x0B53, b'\xca\x04\x00', 4, 'far'),
    'f07c9': (0x232A, 0x07C9, b'\xca\x04\x00', 4, 'far'),
    'f0bd2': (0x26C9, 0x0BD2, b'\xca\x04\x00', 0, 'far'),
    'f0702': (0x24BC, 0x0702, b'\xca\x04\x00', 2, 'far'),
    'ask': (0x232A, 0x0098, b'\xca\x06\x00', 3, 'far'),
    'format': (0x1B55, 0x0F95, b'\xca\x04\x00', 2, 'farnear'),
    'message': (0x232A, 0x041B, b'\xca\x0e\x00', 7, 'far'),
    'f039d': (0x232A, 0x039D, b'\xca\x0c\x00', 6, 'far'),
    'cursor': (0x232A, 0x0EC4, b'\xca\x06\x00', 3, 'far'),
}
_IMAGE = {}
_DATA = []


def image():
    if not _IMAGE:
        for seg, n in ALL_PARTS.items():
            _IMAGE.update(T256.listing_bytes(seg, [f'seg_{seg:04X}_{i:02d}.asm' for i in range(1, n + 1)]))
    return _IMAGE


def data():
    if not _DATA:
        _DATA.append(T256.data_bytes(0, 0x10000))
    return _DATA[0]


class Runner:
    def __init__(self, names):
        runs = []
        for a in sorted(image()):
            if runs and runs[-1][0] + len(runs[-1][1]) == a:
                runs[-1][1].append(image()[a])
            else:
                runs.append((a, bytearray([image()[a]])))
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in runs:
            uc.mem_write(a, bytes(run))
        self.stubs = {}
        for name in names:
            seg, off, code, n, kind = STUBS[name]
            uc.mem_write(seg * 16 + off, code)
            self.stubs[seg * 16 + off] = name
        uc.mem_write(SENT_SEG * 16, b'\xf4')
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        self.uc = uc

    def _hook(self, uc, address, size, user):
        name = self.stubs.get(address)
        if name is None:
            return
        seg, off, code, n, kind = STUBS[name]
        base = SS_SEG * 16 + uc.reg_read(X.UC_X86_REG_SP) + {'far': 4, 'near': 2, 'farnear': 4}[kind]
        words = tuple(int.from_bytes(uc.mem_read(base + 2 * k, 2), 'little') for k in range(n))
        if name == 'cursor':
            words = words + (int.from_bytes(uc.mem_read(DS_SEG * 16 + 0xDE88, 1), 'little'),)       # the key the cursor routine reads
        if name == 'number':
            words = words + (int.from_bytes(uc.mem_read(DS_SEG * 16 + 0xDD64, 2), 'little'),)       # `DS:DD64` is the colour the number is drawn in
        self.events.append((name, words))
        queue = self.values.get(name)
        if queue:
            fx = queue.pop(0)
            if 'ax' in fx:
                uc.reg_write(X.UC_X86_REG_AX, fx['ax'] & 0xFFFF)
            if 'dx' in fx:
                uc.reg_write(X.UC_X86_REG_DX, fx['dx'] & 0xFFFF)
            for at_, b_ in fx.get('ss', {}).items():
                uc.mem_write(SS_SEG * 16 + at_, bytes([b_ & 0xFF]))
            for a_, b_ in fx.get('ds', {}).items():
                uc.mem_write(DS_SEG * 16 + a_, bytes([b_ & 0xFF]))
            bp = uc.reg_read(X.UC_X86_REG_BP)
            for rel, b in fx.get('bp', {}).items():
                uc.mem_write(SS_SEG * 16 + ((bp + rel) & 0xFFFF), bytes([b & 0xFF]))
            for a, b in fx.get('ds', {}).items():
                uc.mem_write(DS_SEG * 16 + a, bytes([b & 0xFF]))
            if fx.get('halt'):
                uc.emu_stop()
            if 'ptr' in fx:                          # the byte the far-pointer argument points at: `ptr` (in the stack segment here)
                uc.mem_write(words[2] * 16 + words[1], bytes([fx['ptr'] & 0xFF]))

    def run(self, entry, args, state, values, near=False):
        uc = self.uc
        self.events, self.values = [], {k: list(v) for k, v in values.items()}
        ds = DS_SEG * 16
        uc.mem_write(ds, bytes(data()))
        for name, (ptr, seg, off, size) in LAYOUT.items():
            uc.mem_write(seg * 16, bytes(0x10000))
        for name, (ptr, seg, off, size) in LAYOUT.items():
            uc.mem_write(ds + ptr, off.to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
            buf = bytearray(size)
            given = state[name]
            buf[:len(given)] = bytes(given)
            uc.mem_write(seg * 16 + off, bytes(buf))
        for addr, raw in state['ds'].items():
            uc.mem_write(ds + addr, bytes(raw))
        base = SS_SEG * 16
        uc.mem_write(base, bytes([state['fill'] & 0xFF]) * 0x10000)
        for addr, raw in state.get('frame', {}).items():
            uc.mem_write(base + addr, bytes(raw))
        sp = 0xFFF0
        ret = [SENT_HOLE] if near else [SENT_SEG, 0]
        uc.mem_write(entry[0] * 16 + SENT_HOLE, b'\xf4')
        for w in list(args) + ret:
            sp -= 2
            uc.mem_write(base + sp, (w & 0xFFFF).to_bytes(2, 'little'))
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG), (X.UC_X86_REG_CS, entry[0]), (X.UC_X86_REG_BP, 0x1000)):
            uc.reg_write(reg, v)
        until = entry[0] * 16 + SENT_HOLE if near else SENT_SEG * 16
        try:
            uc.emu_start(entry[0] * 16 + entry[1], until, count=3000000)
        except unicorn.UcError as e:
            return {'error': str(e), 'events': self.events}
        out = {'events': self.events, 'ax': uc.reg_read(X.UC_X86_REG_AX) & 0xFFFF, 'sp': uc.reg_read(X.UC_X86_REG_SP), 'ds': bytes(uc.mem_read(ds, 0x10000))}
        for name, (ptr, seg, off, size) in LAYOUT.items():
            out[name] = bytes(uc.mem_read(seg * 16 + off, size))
        return out


_CACHE = {}


def call(entry, args, state, values, near=False, drop=()):
    """`drop`: the stubs left out (the routine being run is not stubbed)."""
    names = tuple(sorted(n for n in STUBS if n not in drop))
    if names not in _CACHE:
        _CACHE[names] = Runner(names)
    return _CACHE[names].run(entry, args, state, values, near)
