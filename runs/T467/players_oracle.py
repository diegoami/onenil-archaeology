"""T467: the Players screen `0AB9:CBF0` (F250: the entry's reorder, the key loop, the exit's recount) run as machine code (T256's method: rebuilt from the committed listings and the data segment's hex, Unicorn, 16-bit real mode).

`CBF0` runs for real; everything it calls is stubbed by a `ret`/`retf n` over the callee's first bytes and watched by a code hook: each call is an event `(name, words)` (the words, the top of the stack first) and its
effect comes from the state's script `values[name]` (a queue of `{'ax': value, 'bp': {offset from CBF0's bp: byte}, 'ds': {address: byte}, 'ptr': byte}`): the answer in AX, bytes written into CBF0's frame or the data segment, or a byte
written where the call's far-pointer argument points (the cursor routine `232A:0EC4`).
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


T256 = _load('t467_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SENT_SEG = 0xF000
NCLUB = 16
NMGR = 4
LAYOUT = {'clubs': (0xD7C2, 0x5000, 0x0020, 62 * NCLUB), 'game': (0xD7D2, 0x4000, 0x0010, 0x30 + 40 * NMGR + 8)}
ALL_PARTS = {0x0AB9: 22, 0x1B55: 12, 0x1998: 3, 0x24BC: 4, 0x232A: 2, 0x26C9: 3}
# name: (segment, offset, the return instruction, number of argument words, how it is called: 'far' (retf), 'near' (ret), 'farnear' (a `push cs; call near`: the words follow the return ip and cs))
STUBS = {
    'reorder': (0x1B55, 0x7777, b'\xca\x06\x00', 3, 'far'),
    'mark': (0x24BC, 0x034B, b'\xca\x08\x00', 4, 'far'),
    'text': (0x232A, 0x052F, b'\xca\x08\x00', 4, 'far'),
    'blit': (0x26C9, 0x0A12, b'\xca\x0a\x00', 5, 'far'),
    'getkey': (0x232A, 0x099B, b'\xcb', 0, 'far'),
    'message': (0x232A, 0x041B, b'\xca\x0e\x00', 7, 'far'),
    'rights': (0x1B55, 0x4759, b'\xca\x02\x00', 1, 'far'),
    'ask': (0x232A, 0x0098, b'\xca\x06\x00', 3, 'far'),
    'history': (0x1B55, 0x5E79, b'\xca\x04\x00', 2, 'far'),
    'sell': (0x1B55, 0x66EE, b'\xca\x02\x00', 1, 'far'),
    'cursor': (0x232A, 0x0EC4, b'\xca\x06\x00', 3, 'far'),
    'last': (0x1998, 0x0B76, b'\xcb', 0, 'far'),
    'class': (0x26C9, 0x1986, b'\xca\x02\x00', 1, 'far'),
    'list': (0x0AB9, 0xAC87, b'\xca\x06\x00', 3, 'farnear'),
    'name': (0x0AB9, 0xC0A3, b'\xca\x06\x00', 3, 'farnear'),
    'details': (0x0AB9, 0xABD9, b'\xc2\x04\x00', 2, 'near'),
    'page': (0x0AB9, 0xC3C6, b'\xc2\x02\x00', 1, 'near'),
    'market': (0x0AB9, 0xC866, b'\xc2\x02\x00', 1, 'near'),
    'player': (0x0AB9, 0xC4CD, b'\xc2\x04\x00', 2, 'near'),
    'view': (0x0AB9, 0xAC52, b'\xc2\x02\x00', 1, 'near'),
    'trade': (0x0AB9, 0xB271, b'\xc2\x04\x00', 2, 'near'),
    'help': (0x0AB9, 0x95D1, b'\xc3', 0, 'near'),
    'fixture': (0x0AB9, 0xA0A4, b'\xc2\x06\x00', 3, 'near'),
    'sorting': (0x0AB9, 0xC358, b'\xc2\x02\x00', 1, 'near'),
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
    def __init__(self):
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
        for name, (seg, off, code, n, kind) in STUBS.items():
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
            if 'ptr' in fx:                          # the byte the far-pointer argument points at: `ptr` in the stack segment, `ptr_ds` (default `ptr`) in the data segment
                v = fx['ptr'] if words[2] == SS_SEG else fx.get('ptr_ds', fx['ptr'])
                uc.mem_write(words[2] * 16 + words[1], bytes([v & 0xFF]))

    def run(self, arg, state, values):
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
        for w in [arg, SENT_SEG, 0]:
            sp -= 2
            uc.mem_write(base + sp, (w & 0xFFFF).to_bytes(2, 'little'))
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG), (X.UC_X86_REG_CS, 0x0AB9), (X.UC_X86_REG_BP, 0x1000)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(0x0AB9 * 16 + 0xCBF0, SENT_SEG * 16, count=2000000)
        except unicorn.UcError as e:
            return {'error': str(e), 'events': self.events}
        out = {'events': self.events, 'sp': uc.reg_read(X.UC_X86_REG_SP), 'ds': bytes(uc.mem_read(ds, 0x10000)), 'bp_start': 0xFFE8}
        for name, (ptr, seg, off, size) in LAYOUT.items():
            out[name] = bytes(uc.mem_read(seg * 16 + off, size))
        return out


_CACHE = []


def run(arg, state, values):
    if not _CACHE:
        _CACHE.append(Runner())
    return _CACHE[0].run(arg, state, values)
