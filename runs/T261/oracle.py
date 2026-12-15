"""T261: the cup results screen `01EF:48DB`, run as machine code (as in T256 to T260: rebuilt from the committed listings).

The routines that read a key (`232A:099B`), decode a stored screen (`232A:052F`) and draw a page (`06E8:1B31`, `15E2`, `1615`, `01EF:487C`) are replaced by a
`ret`/`retf` at their entry that Python watches: the key reader writes the next key of a script into the key word `DS:DE88`, the others record their arguments.
The screen's own code, the key translator `06E8:0000`, the chooser `232A:0EC4`/`0E60`, the stepper `24BC:048C`/`042B` and the upper-casing `26C9:1986` run as the listing has them.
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


T256 = _load('t261_t256_oracle', ROOT / 'runs/T256/oracle.py')
T257 = _load('t261_t257_oracle', ROOT / 'runs/T257/oracle.py')
DS_SEG, SS_SEG, SENTINEL_SEG = T256.DS_SEG, T256.SS_SEG, T256.SENTINEL_SEG
KEY = 0xDE88
TABLES = (0x02BD, 0x02D6)             # DS:02BD ... 02D5: the availability weeks, the kinds, two values (from the data listing)
GAME_SEG, GAME_OFF = T257.GAME_SEG, T257.GAME_OFF
STUBS = {       # name: (segment, offset, the return instruction, whether the call is near)
    'key': (0x232A, 0x099B, b'\xcb', False),
    'screen': (0x232A, 0x052F, b'\xca\x08\x00', False),        # 052F(source far, target far)
    'draw2': (0x06E8, 0x1B31, b'\xca\x04\x00', False),         # 1B31(kind, flag)
    'draw_a': (0x06E8, 0x15E2, b'\xca\x06\x00', False),        # 15E2(value, kind, flag)
    'draw_b': (0x06E8, 0x1615, b'\xca\x04\x00', False),        # 1615(kind, flag)
    'all': (0x01EF, 0x487C, b'\xc2\x02\x00', True),            # 487C(flag): near
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x01EF, [f'seg_01EF_{i:02d}.asm' for i in range(1, 8)]))
        _IMAGE.update(T256.listing_bytes(0x06E8, [f'seg_06E8_{i:02d}.asm' for i in range(1, 4)]))
        _IMAGE.update(T256.listing_bytes(0x232A, ['seg_232A_01.asm', 'seg_232A_02.asm']))
        _IMAGE.update(T256.listing_bytes(0x24BC, [f'seg_24BC_0{i}.asm' for i in range(1, 5)]))
        _IMAGE.update(T256.listing_bytes(0x26C9, [f'seg_26C9_0{i}.asm' for i in range(1, 4)]))
    return _IMAGE


class Cups:
    def __init__(self):
        self.runs = []
        for a in sorted(image()):
            if self.runs and self.runs[-1][0] + len(self.runs[-1][1]) == a:
                self.runs[-1][1].append(image()[a])
            else:
                self.runs.append((a, bytearray([image()[a]])))
        self.uc = None

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        uc.mem_write(SENTINEL_SEG * 16, b'\xf4')
        self.at = {}
        for name, (seg, off, code, near) in STUBS.items():
            uc.mem_write(seg * 16 + off, code)
            self.at[seg * 16 + off] = name
        ds = DS_SEG * 16
        uc.mem_write(ds + TABLES[0], T256.data_bytes(*TABLES))
        uc.mem_write(ds + T257.POINTERS['game'], GAME_OFF.to_bytes(2, 'little') + GAME_SEG.to_bytes(2, 'little'))
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        return uc

    def _word(self, uc, k, near=False):
        base = 2 if near else 4
        return int.from_bytes(uc.mem_read(SS_SEG * 16 + uc.reg_read(X.UC_X86_REG_SP) + base + 2 * k, 2), 'little')

    def _hook(self, uc, address, size, user):
        name = self.at.get(address)
        if name is None:
            return
        if name == 'key':
            if not self.keys:
                self.events.append(('out of keys',))
                uc.emu_stop()
                return
            uc.mem_write(DS_SEG * 16 + KEY, self.keys.pop(0).to_bytes(2, 'little'))
        elif name == 'screen':
            self.events.append(('screen', self._word(uc, 2)))               # the source's offset (the first pushed is the higher: 4 words, source first)
        elif name == 'draw2':
            self.events.append(('draw2', self._word(uc, 1), self._word(uc, 0)))            # (kind, flag)
        elif name == 'draw_a':
            self.events.append(('draw_a', self._word(uc, 2), self._word(uc, 1), self._word(uc, 0)))      # (value, kind, flag)
        elif name == 'draw_b':
            self.events.append(('draw_b', self._word(uc, 1), self._word(uc, 0)))           # (kind, flag)
        elif name == 'all':
            self.events.append(('all', self._word(uc, 0, near=True)))

    def run(self, week, keys, max_steps=500000):
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.events, self.keys = [], list(keys)
        ds = DS_SEG * 16
        uc.mem_write(GAME_SEG * 16 + GAME_OFF, bytes([week]) + bytes(15))
        uc.mem_write(ds + KEY, (0).to_bytes(2, 'little'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        sp = 0xFFF0
        for w in (SENTINEL_SEG, 0):
            sp -= 2
            uc.mem_write(stack_lo + sp, w.to_bytes(2, 'little'))
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, 0x01EF), (X.UC_X86_REG_BP, 0)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(0x01EF * 16 + 0x48DB, SENTINEL_SEG * 16, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e), 'events': self.events}
        if self.events and self.events[-1] == ('out of keys',):
            return {'error': 'out of keys', 'events': self.events}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (SENTINEL_SEG, 0):
            return {'error': 'did not return', 'events': self.events}
        return {'events': self.events, 'key': int.from_bytes(uc.mem_read(ds + KEY, 2), 'little'), 'sp': uc.reg_read(X.UC_X86_REG_SP),
                'keys_left': len(self.keys)}
