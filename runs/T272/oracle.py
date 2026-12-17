"""T272: eleven per-record routines of the match engine (`0AB9:561E`, `56EE`, `5728`, `5B52`, `5BC2`, `5C48`, `5CA1`, `5D1F`, `5DA3`, `5E09`, `5EB3`), run as machine code (as in T256 to T268: rebuilt from the
committed listings)

Every routine that is not one of the eleven is replaced by a `ret n` / `retf n` at its entry that Python watches (`STUBS`): it records the arguments it was called with and answers from a script
(the value in AX). The eleven run as the listing has them, through a `call`/`hlt` trampoline in their segment. The routines take a far pointer to a 32-byte scene record (the far routines) or their
parent's frame pointer (the nested near ones: the far pointer is at `[frame + 6]`); the harness puts the record at `REC_SEG:REC_OFF` and points `DS:D7BA` (8-byte rows) and `DS:D7D2` at tables of its own.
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


T256 = _load('t272_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEG = 0x0AB9
TRAMPOLINE = 0xFE00
FRAME = 0xB000                       # the frame pointer the nested routines are given; [FRAME + 6] holds the far pointer to the record, in the stack segment
REC_SEG, REC_OFF = 0x3100, 0x0020    # the scene record (32 bytes); the regions lie above the data segment, which ends at linear 0x38640
ROWS_SEG, BANK_SEG = 0x3200, 0x3300  # what `DS:D7BA` (8-byte rows) and `DS:D7D2` point at
REGIONS = {0x0A90: 0x300, 0xCF40: 0x1A0}      # the data segment's bytes the routines read or write (DS offset: size)
ROWS_SIZE, BANK_SIZE = 0x400, 0x10
STUBS = {     # name: (segment, offset, far, the arguments in the order pushed: 'w' a word, 'x' a word the callee does not read)
    '1F99': (0x0AB9, 0x1F99, True, 'ww'), '1CBB': (0x0AB9, 0x1CBB, True, 'ww'), '1ECC': (0x0AB9, 0x1ECC, True, 'ww'), '1F5E': (0x0AB9, 0x1F5E, True, 'www'),
    '1E9F': (0x0AB9, 0x1E9F, True, 'ww'), '1E4E': (0x0AB9, 0x1E4E, True, 'ww'), '1C1E': (0x0AB9, 0x1C1E, False, 'w'), '1C7E': (0x0AB9, 0x1C7E, False, 'w'),
    '1DB7': (0x0AB9, 0x1DB7, False, 'w'), '1A38': (0x0AB9, 0x1A38, False, ''), '0000': (0x0AB9, 0x0000, False, 'w'), '2C3D': (0x0AB9, 0x2C3D, True, 'www'),
    '2E53': (0x0AB9, 0x2E53, True, 'ww'), '2BC6': (0x0AB9, 0x2BC6, True, 'ww'), '3977': (0x0AB9, 0x3977, True, 'ww'), '32DA': (0x0AB9, 0x32DA, True, 'ww'),
    '20F5': (0x0AB9, 0x20F5, True, 'www'), '2CCD': (0x0AB9, 0x2CCD, True, 'wwww'), '2625': (0x0AB9, 0x2625, True, 'wwww'), '6E28': (0x0AB9, 0x6E28, True, 'ww'),
    '1CD6': (0x0AB9, 0x1CD6, False, ''), '5CC4': (0x0AB9, 0x5CC4, False, 'x'), '00D6': (0x1998, 0x00D6, True, 'w'), '01E0': (0x1998, 0x01E0, True, 'w'),
    '0D3F': (0x24BC, 0x0D3F, True, ''), '076D': (0x232A, 0x076D, True, 'w'),
}
ENTRIES = {     # name: (offset, 'f' far with the far pointer to the record, 'n' near with the parent's frame pointer)
    '561E': (0x561E, 'f'), '56EE': (0x56EE, 'f'), '5728': (0x5728, 'f'), '5B52': (0x5B52, 'n'), '5BC2': (0x5BC2, 'f'), '5C48': (0x5C48, 'n'), '5CA1': (0x5CA1, 'f'),
    '5D1F': (0x5D1F, 'n'), '5DA3': (0x5DA3, 'f'), '5E09': (0x5E09, 'n'), '5EB3': (0x5EB3, 'f'),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, [f'seg_0AB9_{n:02d}.asm' for n in (9, 10)]))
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
        self.calls.append((name,) + tuple(0 if k == 'x' else w for w, k in zip(words, kinds)))
        script = self.rets.get(name)
        uc.reg_write(X.UC_X86_REG_AX, script.pop(0) if script else 0)

    def run(self, name, regions=None, record=b'', rows=b'', bank=b'', rets=None, ax0=0xBEEF, max_steps=100000):
        """`regions` {DS offset: bytes} of REGIONS' windows, `record` the 32 bytes at the far pointer, `rows` / `bank` the tables `DS:D7BA` / `D7D2` point at; `rets` {stub: [AX values]}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.rets = [], {k: list(v) for k, v in (rets or {}).items()}
        ds = DS_SEG * 16
        for lo, size in REGIONS.items():
            uc.mem_write(ds + lo, bytes((regions or {}).get(lo, bytes(size))))
        for off, seg in ((0xD7BA, ROWS_SEG), (0xD7D2, BANK_SEG)):
            uc.mem_write(ds + off, (0).to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
        uc.mem_write(ROWS_SEG * 16, bytes(rows).ljust(ROWS_SIZE, b'\0'))
        uc.mem_write(BANK_SEG * 16, bytes(bank).ljust(BANK_SIZE, b'\0'))
        uc.mem_write(linear(REC_SEG, REC_OFF), bytes(record).ljust(0x20, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        uc.mem_write(stack_lo + FRAME + 6, REC_OFF.to_bytes(2, 'little') + REC_SEG.to_bytes(2, 'little'))
        offset, kind = ENTRIES[name]
        sp = 0xFFF0
        words = [REC_SEG, REC_OFF] if kind == 'f' else [FRAME]
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, word.to_bytes(2, 'little'))
        start = sp
        t = SEG * 16 + TRAMPOLINE
        if kind == 'f':
            uc.mem_write(t, b'\x9a' + offset.to_bytes(2, 'little') + SEG.to_bytes(2, 'little') + b'\xf4')
            end = t + 5
        else:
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
        return {'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'calls': self.calls, 'record': bytes(uc.mem_read(linear(REC_SEG, REC_OFF), 0x20)),
                'regions': {lo: bytes(uc.mem_read(ds + lo, size)) for lo, size in REGIONS.items()}}
