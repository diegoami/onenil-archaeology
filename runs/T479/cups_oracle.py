"""T479: the domestic cups' round draw `06E8:0AD1`, the second-leg week `102E`, the table lookup `106A` and the survivors' collection `1081`, run as machine code (T256's method: rebuilt from the committed listings and the data segment's hex, Unicorn, 16-bit real mode).

The four run for real, and `24BC:01C2` (a block move) too; their other callees are stubbed by a `ret`/`retf n` over the first bytes and watched by a code hook: each call is an event `(name, words)` (the words, the top of the stack first)
and its answer comes from the state's script `values[name]` (a queue of `{'ax': value}`).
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


T256 = _load('t479_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SENT_SEG = 0xF000
SENT_HOLE = 0x9000
LAYOUT = {'game': (0xD7D2, 0x4000, 0x0010, 0x100), 'calendar': (0xD7CA, 0x6000, 0x0030, 174 * 16)}
FRAME = 0x2000
ALL_PARTS = {0x06E8: 6, 0x1B55: 12, 0x24BC: 4, 0x232A: 2, 0x01EF: 7}
STUBS = {
    'round': (0x06E8, 0x0926, b'\xc2\x02\x00', 1, 'near'),
    'pair': (0x06E8, 0x0A44, b'\xc2\x06\x00', 3, 'near'),
    'draw': (0x06E8, 0x08A3, b'\xc2\x08\x00', 4, 'near'),
    'screen': (0x06E8, 0x1B31, b'\xca\x04\x00', 2, 'farnear'),
    'f3d6d': (0x1B55, 0x3D6D, b'\xca\x02\x00', 1, 'far'),
    'f34b1': (0x1B55, 0x34B1, b'\xca\x06\x00', 3, 'far'),
    'f1ada': (0x1B55, 0x1ADA, b'\xca\x06\x00', 3, 'far'),
    'f4b1c': (0x1B55, 0x4B1C, b'\xca\x04\x00', 2, 'far'),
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
        if name == 'screen':
            words = words + (int.from_bytes(uc.mem_read(DS_SEG * 16 + 0x2D6, 1), 'little'),)       # `DS:02D6` is set while the screen runs
        self.events.append((name, words))
        queue = self.values.get(name)
        if queue:
            fx = queue.pop(0)
            if 'ax' in fx:
                uc.reg_write(X.UC_X86_REG_AX, fx['ax'] & 0xFFFF)
            bp = uc.reg_read(X.UC_X86_REG_BP)
            for rel, b in fx.get('bp', {}).items():
                uc.mem_write(SS_SEG * 16 + ((bp + rel) & 0xFFFF), bytes([b & 0xFF]))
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
        out = {'stack': bytes(uc.mem_read(base + FRAME - 0x20, 0x40)), 'top': bytes(uc.mem_read(base + 0xFFC0, 0x40)), 'events': self.events, 'ax': uc.reg_read(X.UC_X86_REG_AX) & 0xFFFF, 'sp': uc.reg_read(X.UC_X86_REG_SP), 'ds': bytes(uc.mem_read(ds, 0x10000))}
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
