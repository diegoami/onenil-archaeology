"""T326: three routines of the match engine that draw from the random stream and that no finding reads: `0AB9:19CA` (the 255-entry table of draws and the stored bank word), `A34D` (a club's three
draws of the bit byte) and `86E9` (the match's state at its start), run as machine code (as in T256 to T322: rebuilt from the committed listings)

Every routine that is not one of the three is replaced by a `ret n` / `retf n` at its entry that Python watches (`STUBS`): it records the arguments it was called with and answers from a script (the value
in AX; the draw `232A:076D(n)` answers a value of 0 ... n - 1 when the script gives one). The two library routines that set and clear a bit in a byte, `232A:00D5` and `00F8` (F162), run as the listing has them
inside `A34D`. The tables the routines reach through far pointers in the data segment (`DS:D7C2` the 62-byte club rows, `D7D2` the bank, `DE84` the word `19CA` stores) are the harness's own, above the data
segment's end (linear 0x38640).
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


T256 = _load('t326_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEG = 0x0AB9
TRAMPOLINE = 0xFE00
CLUBS_SEG, BANK_SEG, STORE_SEG = 0x3C00, 0x3D00, 0x3F00      # what `DS:D7C2` (62-byte club rows), `D7D2` (the bank) and `DE84` (the word `19CA` stores) point at
TABLE_SIZE = 0x400
BANK_SIZE = 0x10
REGIONS = {0x0380: 0x10, 0x0CD0: 0x110, 0xCF00: 0x300, 0xD6D0: 0x40, 0xDCC0: 0x8, 0xDD50: 0x10}      # the data segment's bytes the routines read or write (DS offset: size)
# name: (segment, offset, far return, the arguments in the order pushed: 'w' a word, 'b' a byte pushed from AL (the stub logs its low byte), 'x' a word the callee does not read)
STUBS = {
    '076D': (0x232A, 0x076D, True, 'w'), '0222': (0x24BC, 0x0222, True, 'wwww'), '0D3F': (0x24BC, 0x0D3F, True, ''), '09E9': (0x1998, 0x09E9, True, 'ww'), '0987': (0x1998, 0x0987, True, 'ww'),
    '8663': (0x0AB9, 0x8663, True, 'www'), '0E7A': (0x1B55, 0x0E7A, True, 'w'), '164F': (0x0AB9, 0x164F, False, ''), 'A23C': (0x0AB9, 0xA23C, False, 'b'), '0C23': (0x1998, 0x0C23, True, 'wb'),
}
ENTRIES = {     # name: (offset, the arguments pushed: the number of words)
    '19CA': (0x19CA, 0), 'A34D': (0xA34D, 3), '86E9': (0x86E9, 0),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, [f'seg_0AB9_{n:02d}.asm' for n in (3, 14, 16)]))
        _IMAGE.update(T256.listing_bytes(0x232A, ['seg_232A_01.asm']))      # `232A:00D5` and `00F8` run as the listing has them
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
        self.at = {linear(s, o): name for name, (s, o, f, k) in STUBS.items()}

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        for name, (s, o, far, kinds) in STUBS.items():
            n = 2 * len(kinds)
            uc.mem_write(linear(s, o), (b'\xca' if far else b'\xc2') + n.to_bytes(2, 'little') if n else (b'\xcb' if far else b'\xc3'))
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        return uc

    def _hook(self, uc, address, size, user):
        name = self.at.get(address)
        if name is None:
            return
        _s, _o, far, kinds = STUBS[name]
        sp = uc.reg_read(X.UC_X86_REG_SP) + (4 if far else 2)
        words = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + 2 * i, 2), 'little') for i in range(len(kinds))][::-1]      # in the order pushed
        self.calls.append((name,) + tuple(0 if k == 'x' else w & 0xFF if k == 'b' else w for w, k in zip(words, kinds)))
        script = self.rets.get(name)
        uc.reg_write(X.UC_X86_REG_AX, script.pop(0) if script else 0)

    def run(self, name, args=(), regions=None, clubs=b'', bank=b'', rets=None, ax0=0xBEEF, max_steps=400000):
        """`args` the words pushed, `regions` {DS offset: bytes} of REGIONS' windows, `clubs` / `bank` the tables `DS:D7C2` / `D7D2` point at; `rets` {stub: [AX values]}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.rets = [], {k: list(v) for k, v in (rets or {}).items()}
        ds = DS_SEG * 16
        for lo, size in REGIONS.items():
            uc.mem_write(ds + lo, bytes((regions or {}).get(lo, bytes(size))))
        for off, seg in ((0xD7C2, CLUBS_SEG), (0xD7D2, BANK_SEG), (0xDE84, STORE_SEG)):
            uc.mem_write(ds + off, (0).to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
        uc.mem_write(CLUBS_SEG * 16, bytes(clubs).ljust(TABLE_SIZE, b'\0'))
        uc.mem_write(BANK_SEG * 16, bytes(bank).ljust(BANK_SIZE, b'\0'))
        uc.mem_write(STORE_SEG * 16, bytes(16))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        offset, count = ENTRIES[name]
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
                'clubs': bytes(uc.mem_read(CLUBS_SEG * 16, TABLE_SIZE))[:len(clubs)], 'store': bytes(uc.mem_read(STORE_SEG * 16, 16)),
                'regions': {lo: bytes(uc.mem_read(ds + lo, size)) for lo, size in REGIONS.items()}}
