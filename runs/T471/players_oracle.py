"""T471: the new game's main menu loop `0006:1B52`, the page-keys screen `0006:0F7B` and the key upper-caser `26C9:1986`, run as machine code (T256's method: rebuilt from the committed listings and the data segment's hex, Unicorn, 16-bit real mode).

The three run for real; everything they call except `26C9:1986` is stubbed by a `ret`/`retf n` over the callee's first bytes and watched by a code hook: each call is an event `(name, words)` (the words, the top of the stack first) and its
effect comes from the state's script `values[name]` (a queue of `{'ax': value, 'bp': {offset from the routine's bp: byte}, 'ds': {address: byte}, 'ptr': byte, 'halt': True}`): the answer in AX, bytes written into the frame or the data segment, a byte
written where the call's far-pointer argument points, or the end of the run (the menu loop never returns).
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


T256 = _load('t471_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SENT_SEG = 0xF000
SENT_HOLE = 0x9000
NMGR = 3
SPAN = 0x233A                         # the bytes of one manager's block in the table at `DS:DCE2` (0F7B)
TABLE_BASE = 0x3000                   # the table's offset in its segment (the harness's)
LAYOUT = {'game': (0xD7D2, 0x4000, 0x0010, 0x100), 'table': (0xDCE2, 0x5000, TABLE_BASE, SPAN * NMGR + 0x400)}
ALL_PARTS = {0x0006: 3, 0x0AB9: 22, 0x1B55: 12, 0x1998: 3, 0x24BC: 4, 0x232A: 2, 0x26C9: 3, 0x01EF: 7}
# name: (segment, offset, the return instruction, number of argument words, how it is called: 'far' (retf), 'near' (ret), 'farnear' (a `push cs; call near`: the words follow the return ip and cs))
STUBS = {
    'text': (0x232A, 0x052F, b'\xca\x08\x00', 4, 'far'),
    'format': (0x1B55, 0x795A, b'\xcb', 3, 'far'),                  # leaves its three words for the call that follows
    'message': (0x232A, 0x041B, b'\xca\x0e\x00', 7, 'far'),
    'mark': (0x232A, 0x0203, b'\xca\x06\x00', 3, 'far'),
    'header': (0x0006, 0x1197, b'\xc3', 0, 'near'),
    'blank': (0x0006, 0x144B, b'\xc3', 0, 'near'),
    'club': (0x1B55, 0x345A, b'\xca\x04\x00', 2, 'far'),
    'menu': (0x232A, 0x0F8B, b'\xca\x06\x00', 3, 'far'),
    'unknown': (0x232A, 0x0783, b'\xca\x02\x00', 1, 'far'),
    'f_d2': (0x1B55, 0x0E40, b'\xcb', 0, 'far'),
    'f_cf': (0x1B55, 0x0DE2, b'\xcb', 0, 'far'),
    'f_0d': (0x1B55, 0x3108, b'\xcb', 0, 'far'),
    'fines': (0x0AB9, 0x966F, b'\xca\x02\x00', 1, 'far'),
    'players': (0x0AB9, 0xCBF0, b'\xca\x02\x00', 1, 'far'),
    'cost': (0x1B55, 0x40DF, b'\xca\x04\x00', 2, 'far'),
    'ask': (0x232A, 0x0098, b'\xca\x06\x00', 3, 'far'),
    'screen': (0x0006, 0x07A1, b'\xca\x02\x00', 1, 'farnear'),
    'week': (0x01EF, 0x4D08, b'\xcb', 0, 'far'),
    'row5': (0x01EF, 0x0EA4, b'\xcb', 0, 'far'),
    'row6': (0x01EF, 0x1569, b'\xcb', 0, 'far'),
    'row7': (0x01EF, 0x3524, b'\xcb', 0, 'far'),
    'row8': (0x01EF, 0x4743, b'\xca\x02\x00', 1, 'far'),
    'row9': (0x01EF, 0x3EE3, b'\xca\x04\x00', 2, 'far'),
    'row10': (0x01EF, 0x48DB, b'\xcb', 0, 'far'),
    'row11': (0x1B55, 0x42D7, b'\xca\x02\x00', 1, 'far'),
    'row13': (0x01EF, 0x1D7A, b'\xcb', 0, 'far'),
    'row14': (0x0006, 0x0F7B, b'\xc3', 0, 'near'),
    'row15': (0x0006, 0x1A67, b'\xc3', 0, 'near'),
    'row17': (0x0006, 0x10BF, b'\xc3', 0, 'near'),
    'row18': (0x1B55, 0x38EF, b'\xcb', 0, 'far'),
    'page': (0x0006, 0x0C1E, b'\xc2\x02\x00', 1, 'near'),
    'row': (0x24BC, 0x04C0, b'\xca\x08\x00', 4, 'far'),
    'cursor': (0x232A, 0x0F16, b'\xca\x06\x00', 3, 'far'),
    'blit': (0x26C9, 0x0A12, b'\xca\x0a\x00', 5, 'far'),
    'getkey': (0x232A, 0x099B, b'\xcb', 0, 'far'),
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
        self.events.append((name, words))
        queue = self.values.get(name)
        if queue:
            fx = queue.pop(0)
            if 'ax' in fx:
                uc.reg_write(X.UC_X86_REG_AX, fx['ax'] & 0xFFFF)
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
        out = {'stack': bytes(uc.mem_read(base + 0xFFC0, 0x40)), 'events': self.events, 'ax': uc.reg_read(X.UC_X86_REG_AX) & 0xFFFF, 'sp': uc.reg_read(X.UC_X86_REG_SP), 'ds': bytes(uc.mem_read(ds, 0x10000))}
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
