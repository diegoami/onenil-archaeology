"""T284: eight routines of the match engine that findings mention without reading (`0AB9:69B8`, `6DC0`, `7B7B`, `7D53`, `7DD3`, `A3D6`, `A464`, `A837`), run as machine code (as in T256 to T281: rebuilt from
the committed listings)

Every routine that is not one of the eight is replaced by a `ret n` / `retf n` at its entry that Python watches (`STUBS`): it records the arguments it was called with and answers from a script (the
value in AX). The two library routines that set a bit in a byte, `232A:00D5` and `00F8` (F162), run as the listing has them inside `A3D6` and `A464`. The tables the routines reach through far pointers
in the data segment (`DS:D7BA`, `D7BE`, `D7C2`, `D7D2`) are the harness's own, above the data segment's end (linear 0x38640).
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


T256 = _load('t284_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEG = 0x0AB9
TRAMPOLINE = 0xFE00
ROWS_SEG, ROWS15_SEG, CLUBS_SEG, BANK_SEG = 0x3A00, 0x3B00, 0x3C00, 0x3D00   # what `DS:D7BA` (8-byte rows), `D7BE` (15-byte rows), `D7C2` (62-byte club rows) and `D7D2` (the bank) point at
TABLE_SIZE = 0x400
BANK_SIZE = 0x10
TABLE = (0xA338, 0xA33A)
REGIONS = {0x0A80: 0x310, 0xCC00: 0x5E0, 0xD680: 0x80, 0xDD50: 0x20}      # the data segment's bytes the routines read or write (DS offset: size)
STUBS = {     # name: (segment, offset, far, the arguments in the order pushed: 'w' a word, 'b' a byte pushed from AL (the stub logs its low byte), 'x' a word the callee does not read)
    '1C7E': (0x0AB9, 0x1C7E, False, 'w'), '7A02': (0x0AB9, 0x7A02, False, ''), '1C1E': (0x0AB9, 0x1C1E, False, 'w'), '022E': (0x232A, 0x022E, True, ''),
    '7C3F': (0x0AB9, 0x7C3F, False, ''), 'D5D6': (0x0AB9, 0xD5D6, False, 'w'), '045C': (0x1998, 0x045C, True, 'ww'), '0A12': (0x26C9, 0x0A12, True, 'wwwww'),
    '00D6': (0x0AB9, 0x00D6, False, 'ww'), '1E14': (0x0AB9, 0x1E14, False, 'w'), '01E0': (0x1998, 0x01E0, True, 'w'), 'F00D6': (0x1998, 0x00D6, True, 'w'),
    '6D83': (0x0AB9, 0x6D83, False, ''), '1DE2': (0x0AB9, 0x1DE2, False, 'w'), '1ECC': (0x0AB9, 0x1ECC, True, 'ww'), '1A18': (0x0AB9, 0x1A18, False, 'b'),
    '6935': (0x0AB9, 0x6935, False, 'w'), '21D7': (0x0AB9, 0x21D7, False, ''), '5B21': (0x0AB9, 0x5B21, False, ''), 'A5BE': (0x0AB9, 0xA5BE, False, 'x'),
    'A613': (0x0AB9, 0xA613, False, 'wx'), 'A741': (0x0AB9, 0xA741, False, 'x'), 'A7BB': (0x0AB9, 0xA7BB, False, 'x'), '164F': (0x0AB9, 0x164F, False, ''),
    '19A0': (0x0AB9, 0x19A0, False, ''), '0259': (0x24BC, 0x0259, True, 'ww'), '6589': (0x0AB9, 0x6589, True, 'ww'), '63E3': (0x0AB9, 0x63E3, True, 'ww'),
    '6849': (0x0AB9, 0x6849, True, 'ww'), '0D1C': (0x24BC, 0x0D1C, True, 'w'), '4E0C': (0x1B55, 0x4E0C, True, 'w'), '0C23': (0x1998, 0x0C23, True, 'wb'),
    '076D': (0x232A, 0x076D, True, 'w'),
}
ENTRIES = {     # name: (offset, the arguments pushed: the number of words)
    '69B8': (0x69B8, 0), '6DC0': (0x6DC0, 0), '7B7B': (0x7B7B, 1), '7D53': (0x7D53, 0), '7DD3': (0x7DD3, 0), 'A3D6': (0xA3D6, 2), 'A464': (0xA464, 2), 'A837': (0xA837, 3),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, [f'seg_0AB9_{n:02d}.asm' for n in (11, 12, 13, 16)]))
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

    def run(self, name, args=(), regions=None, rows8=b'', rows15=b'', clubs=b'', bank=b'', rets=None, ax0=0xBEEF, max_steps=200000):
        """`args` the words pushed, `regions` {DS offset: bytes} of REGIONS' windows, `rows8` / `rows15` / `clubs` / `bank` the tables `DS:D7BA` / `D7BE` / `D7C2` / `D7D2` point at; `rets` {stub: [AX values]}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.rets = [], {k: list(v) for k, v in (rets or {}).items()}
        ds = DS_SEG * 16
        uc.mem_write(ds + TABLE[0], T256.data_bytes(*TABLE))
        for lo, size in REGIONS.items():
            uc.mem_write(ds + lo, bytes((regions or {}).get(lo, bytes(size))))
        for off, seg in ((0xD7BA, ROWS_SEG), (0xD7BE, ROWS15_SEG), (0xD7C2, CLUBS_SEG), (0xD7D2, BANK_SEG)):
            uc.mem_write(ds + off, (0).to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
        uc.mem_write(ROWS_SEG * 16, bytes(rows8).ljust(TABLE_SIZE, b'\0'))
        uc.mem_write(ROWS15_SEG * 16, bytes(rows15).ljust(TABLE_SIZE, b'\0'))
        uc.mem_write(CLUBS_SEG * 16, bytes(clubs).ljust(TABLE_SIZE, b'\0'))
        uc.mem_write(BANK_SEG * 16, bytes(bank).ljust(BANK_SIZE, b'\0'))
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
                'rows15': bytes(uc.mem_read(ROWS15_SEG * 16, TABLE_SIZE))[:len(rows15)], 'clubs': bytes(uc.mem_read(CLUBS_SEG * 16, TABLE_SIZE))[:len(clubs)],
                'regions': {lo: bytes(uc.mem_read(ds + lo, size)) for lo, size in REGIONS.items()}}
