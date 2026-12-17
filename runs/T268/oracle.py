"""T268: fourteen routines of the match engine (`0AB9:43D2`, `406A`, `474B`, `4B4C`, `57E3`, `5902`, `5996`, `59B7`, `5A06`, `5A56`, `5A81`, `5AB6`, `5B21`, `5CC4`), run as machine code (as in T256 to T266:
rebuilt from the committed listings)

Every routine that is not one of the fourteen is replaced by a `ret n` / `retf n` at its entry that Python watches (`STUBS`): it records the arguments it was called with and answers from a script
(the value in AX). The fourteen run as the listing has them, near, through a `call`/`hlt` trampoline in their segment; `57E3` runs for real where `59B7` and `5902` call it.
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


T256 = _load('t268_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEG = 0x0AB9
TRAMPOLINE = 0xFE00
FRAME = 0xB000                       # the frame pointer the nested routines (`406A`, `474B`) are given: [FRAME + 6] the far pointer, [FRAME - 2] a byte, in the stack segment
REGIONS = {0x09E0: 0x60, 0x0CD0: 0x110, 0xCC00: 0x640, 0xD5E4: 0x200}      # the data segment's bytes the routines read or write (DS offset: size); the records 25 bytes each from DS:CCEF
TABLE = (0xA338, 0xA33A)
STUBS = {     # name: (segment, offset, far, kinds of the arguments in the order pushed ('b' a byte pushed from AL, 'w' a word))
    '0000': (0x0AB9, 0x0000, False, 'w'), '1455': (0x0AB9, 0x1455, False, 'bww'), '19A0': (0x0AB9, 0x19A0, False, ''), '1A18': (0x0AB9, 0x1A18, False, 'b'),
    '1C7E': (0x0AB9, 0x1C7E, False, 'b'), '1CBB': (0x0AB9, 0x1CBB, True, 'ww'), '1CD6': (0x0AB9, 0x1CD6, False, ''), '1D3A': (0x0AB9, 0x1D3A, False, ''),
    '1DB7': (0x0AB9, 0x1DB7, False, 'b'), '1E14': (0x0AB9, 0x1E14, False, 'w'), '1ECC': (0x0AB9, 0x1ECC, True, 'ww'), '207F': (0x0AB9, 0x207F, True, 'www'),
    '20F5': (0x0AB9, 0x20F5, True, 'www'), '215D': (0x0AB9, 0x215D, True, 'ww'), '577F': (0x0AB9, 0x577F, False, 'bw'), '6B2F': (0x0AB9, 0x6B2F, False, ''),
    'B6BD': (0x0AB9, 0xB6BD, False, 'bb'), '0E7A': (0x1B55, 0x0E7A, True, 'w'), '01E0': (0x1998, 0x01E0, True, 'w'),
}
ENTRIES = {     # name: (offset, the arguments in the order pushed: 'w' a word, 'F' the frame pointer)
    '406A': (0x406A, 'F'), '43D2': (0x43D2, 'w'), '474B': (0x474B, 'wF'), '4B4C': (0x4B4C, 'w'), '57E3': (0x57E3, 'ww'), '5902': (0x5902, 'www'), '5996': (0x5996, 'ww'),
    '59B7': (0x59B7, ''), '5A06': (0x5A06, ''), '5A56': (0x5A56, ''), '5A81': (0x5A81, 'ww'), '5AB6': (0x5AB6, 'w'), '5B21': (0x5B21, ''), '5CC4': (0x5CC4, 'w'),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, [f'seg_0AB9_{n:02d}.asm' for n in (7, 8, 9, 10)]))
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
        self.calls.append((name,) + tuple(w & 0xFF if k == 'b' else w for w, k in zip(words, kinds)))
        script = self.rets.get(name)
        uc.reg_write(X.UC_X86_REG_AX, script.pop(0) if script else 0)

    def run(self, name, args=(), regions=None, frame=None, rets=None, ax0=0xBEEF, max_steps=100000):
        """`regions` {DS offset: bytes} of REGIONS' windows, `frame` (offset, segment, byte): the far pointer at [FRAME + 6] and the byte at [FRAME - 2]; `rets` {stub: [AX values]}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.rets = [], {k: list(v) for k, v in (rets or {}).items()}
        ds = DS_SEG * 16
        uc.mem_write(ds + TABLE[0], T256.data_bytes(*TABLE))
        for lo, size in REGIONS.items():
            uc.mem_write(ds + lo, bytes((regions or {}).get(lo, bytes(size))))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        off, seg, byte = frame or (0, 0, 0)
        uc.mem_write(stack_lo + FRAME + 6, off.to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
        uc.mem_write(stack_lo + FRAME - 2, bytes([byte]))
        offset, kinds = ENTRIES[name]
        sp = 0xFFF0
        given = list(args)
        for kind in kinds:
            sp -= 2
            uc.mem_write(stack_lo + sp, ((FRAME if kind == 'F' else given.pop(0)) & 0xFFFF).to_bytes(2, 'little'))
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
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(kinds) * 2, 'calls': self.calls,
                'regions': {lo: bytes(uc.mem_read(ds + lo, size)) for lo, size in REGIONS.items()}}
