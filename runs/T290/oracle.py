"""T290: the screen routine `0AB9:D5D6` (a two-column menu: the screen block copies, the set membership of the side, the redraw, the key loop), run as machine code (as in T256 to T287: rebuilt from the
committed listings)

Every routine that is not `D5D6` is replaced by a `ret n` / `retf n` at its entry that Python watches (`STUBS`): it records the stack words it pops (in the order pushed; a Pascal-runtime routine
that pops fewer words than were pushed leaves the others for the next one, as the listing's `retf n` does), may log registers (`0E1F`), answers from a script (AX, and DX for `0E1F`) and may write
bytes: of the data segment (`(offset, byte)`) or of the routine's own frame (`('bp', offset, byte)`: the menu's selection `[bp-5]` and the set tables).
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


T256 = _load('t290_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEG = 0x0AB9
TRAMPOLINE = 0xFE00
TABLE_SEG, BANK_SEG = 0x3E00, 0x3D00          # what `DS:D7CA` (the table of 0xAE-byte rows) and `DS:D7D2` (the bank) point at
TABLE_SIZE = 0x400
BANK_SIZE = 0x10
REGIONS = {0x0A80: 0x310, 0xD080: 0x40, 0xD6E0: 0x10, 0xDCB0: 0x20, 0xDD50: 0x20, 0xDE80: 0x10}      # the data segment's bytes the routine reads or writes (DS offset: size)
# name: (segment, offset, far return, the words popped in the order pushed: 'w' a word, 'b' a byte pushed from AL (the stub logs its low byte), registers logged at the entry)
STUBS = {
    '164F': (0x0AB9, 0x164F, False, '', ()), '0A12': (0x26C9, 0x0A12, True, 'wwwww', ()), '0E1F': (0x26C9, 0x0E1F, True, '', ('AX', 'DX')), '0D94': (0x26C9, 0x0D94, True, 'w', ()),
    '0DAA': (0x26C9, 0x0DAA, True, 'b', ()), '052F': (0x232A, 0x052F, True, 'wwww', ()), '0EE3': (0x1B55, 0x0EE3, True, 'www', ()), '142B': (0x1B55, 0x142B, True, 'ww', ()),
    '041B': (0x232A, 0x041B, True, 'wwwwwww', ()), '4759': (0x1B55, 0x4759, True, 'b', ()), '07C9': (0x232A, 0x07C9, True, 'ww', ()), '0283': (0x232A, 0x0283, True, 'wwwwww', ()),
    '0E7A': (0x1B55, 0x0E7A, True, 'w', ()), '034B': (0x24BC, 0x034B, True, 'wwww', ()), '0203': (0x232A, 0x0203, True, 'www', ()), '0F8B': (0x232A, 0x0F8B, True, 'www', ()),
    '3108': (0x1B55, 0x3108, True, '', ()), '1986': (0x26C9, 0x1986, True, 'b', ()), '966F': (0x0AB9, 0x966F, True, 'w', ()), '9702': (0x0AB9, 0x9702, True, 'ww', ()),
    'D1DD': (0x0AB9, 0xD1DD, False, 'w', ()), 'D29E': (0x0AB9, 0xD29E, False, 'w', ()), '045C': (0x1998, 0x045C, True, 'ww', ()),
}
# the routine run for real, entered from the trampoline: name: (offset, the number of words pushed, far return)
ENTRIES = {'D5D6': (0xD5D6, 1, False)}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, ['seg_0AB9_20.asm']))
    return _IMAGE


def linear(seg, off):
    return seg * 16 + off


class Scene:
    def __init__(self):
        self.runs = []
        for a in sorted(image()):
            if self.runs and self.runs[-1][0] + len(self.runs[-1][1]) == a:
                self.runs[-1][1].append(image()[a])
            else:
                self.runs.append((a, bytearray([image()[a]])))
        self.uc = None
        self.at = {linear(s, o): name for name, (s, o, f, k, r) in STUBS.items()}

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        for name, (s, o, far, kinds, regs) in STUBS.items():
            n = 2 * len(kinds)
            uc.mem_write(linear(s, o), (b'\xca' if far else b'\xc2') + n.to_bytes(2, 'little') if n else (b'\xcb' if far else b'\xc3'))
        for address in self.at:                             # at the stubs' entries only (a hook on every instruction is slow)
            uc.hook_add(unicorn.UC_HOOK_CODE, self._hook, begin=address, end=address)
        return uc

    def _hook(self, uc, address, size, user):
        name = self.at.get(address)
        if name is None:
            return
        _s, _o, far, kinds, regs = STUBS[name]
        sp = uc.reg_read(X.UC_X86_REG_SP) + (4 if far else 2)
        raw = uc.mem_read(SS_SEG * 16 + sp, 2 * len(kinds)) if kinds else b''      # one read for all the words
        words = [raw[2 * i] | raw[2 * i + 1] << 8 for i in range(len(kinds))][::-1]      # in the order pushed
        logged = [uc.reg_read({'AX': X.UC_X86_REG_AX, 'DX': X.UC_X86_REG_DX}[r]) for r in regs]
        self.calls.append((name,) + tuple(w & 0xFF if k == 'b' else w for w, k in zip(words, kinds)) + tuple(logged))
        script = self.rets.get(name)
        uc.reg_write(X.UC_X86_REG_AX, script.pop(0) if script else 0)
        dx = self.rets.get(name + '.dx')
        uc.reg_write(X.UC_X86_REG_DX, dx.pop(0) if dx else 0)
        queue = self.effects.get(name)
        if queue:
            bp = uc.reg_read(X.UC_X86_REG_BP)
            for effect in queue.pop(0):
                if effect[0] == 'bp':
                    uc.mem_write(SS_SEG * 16 + ((bp + effect[1]) & 0xFFFF), bytes([effect[2]]))
                else:
                    uc.mem_write(DS_SEG * 16 + effect[0], bytes([effect[1]]))

    def run(self, name, args=(), regions=None, table=b'', bank=b'', rets=None, effects=None, ax0=0xBEEF, max_steps=400000):
        """`args` the words pushed, `regions` {DS offset: bytes} of REGIONS' windows, `table` / `bank` what `DS:D7CA` / `D7D2` point at; `rets` {stub: [AX values]} (`name.dx`: DX values);
        `effects` {stub: [[(DS offset, byte) | ('bp', frame offset, byte), ...], ...]} what a stub writes at its successive calls."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.rets = [], {k: list(v) for k, v in (rets or {}).items()}
        self.effects = {k: [list(e) for e in v] for k, v in (effects or {}).items()}
        ds = DS_SEG * 16
        for lo, size in REGIONS.items():
            uc.mem_write(ds + lo, bytes((regions or {}).get(lo, bytes(size))))
        for off, seg in ((0xD7CA, TABLE_SEG), (0xD7D2, BANK_SEG)):
            uc.mem_write(ds + off, (0).to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
        uc.mem_write(TABLE_SEG * 16, bytes(table).ljust(TABLE_SIZE, b'\0'))
        uc.mem_write(BANK_SEG * 16, bytes(bank).ljust(BANK_SIZE, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        offset, count, far = ENTRIES[name]
        sp = 0xFFF0
        words = (list(args) + [0] * count)[:count]
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        t = SEG * 16 + TRAMPOLINE
        rel = (offset - (TRAMPOLINE + 3)) & 0xFFFF
        uc.mem_write(t, b'\xe8' + rel.to_bytes(2, 'little') + b'\xf4')
        end = t + 3
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, SEG), (X.UC_X86_REG_BP, 0), (X.UC_X86_REG_AX, ax0), (X.UC_X86_REG_DX, 0xDEAD)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(t, end, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (SEG, end - SEG * 16):
            return {'error': 'did not return'}
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'calls': self.calls,
                'regions': {lo: bytes(uc.mem_read(ds + lo, size)) for lo, size in REGIONS.items()}}
