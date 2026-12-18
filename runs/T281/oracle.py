"""T281: six routines of the match engine's penalty shoot-out and its screens (`0AB9:7E73`, `7EBE`, `88DA`, `8256`, `8354`, `95D1`), run as machine code (as in T256 to T278: rebuilt from the committed
listings)

Every routine that is not one of the six is replaced by a `ret n` / `retf n` at its entry that Python watches (`STUBS`): it records the arguments it was called with and answers from a script (the
value in AX), and may write bytes of the data segment from a script of **effects** (the waiting loops of `8354` and `95D1` end on a flag or a key that another routine sets). The routine `24BC:0203`
(the swap of n bytes that `8256` uses to sort) runs as the listing has it. `8256` and `8354` are nested: they take their parent's frame pointer `FRAME` and read and write the parent's locals below it
(the harness gives them 0x90 bytes, `FRAME - 0x80` ... `FRAME + 0x10`, in the stack segment); `95D1` reads the 15-byte rows `DS:D7BE` points at.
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


T256 = _load('t281_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEG = 0x0AB9
TRAMPOLINE = 0xFE00
FRAME = 0xB000                       # the frame pointer the nested routines are given; [FRAME + 6] holds the far pointer to the record, in the stack segment
ROWS_SEG, ROWS15_SEG = 0x3A00, 0x3B00  # what `DS:D7BA` (8-byte rows) and `DS:D7BE` (15-byte rows) point at; the regions lie above the data segment, which ends at linear 0x38640
ROWS_SIZE = 0x400
FRAME_LOW, FRAME_HIGH = 0x80, 0x10    # the parent's frame the nested routines read and write: FRAME - 0x80 ... FRAME + 0x10
TABLE = (0xA338, 0xA33A)
REGIONS = {0x0A80: 0x310, 0xCC00: 0x5E0, 0xD680: 0x80, 0xDA80: 0x100, 0xDD50: 0x20, 0xDE80: 0x10, 0x9A20: 0x10}      # the data segment's bytes the routines read or write (DS offset: size)
STUBS = {     # name: (segment, offset, far, the arguments in the order pushed: 'w' a word)
    '1E14': (0x0AB9, 0x1E14, False, 'w'), 'D5D6': (0x0AB9, 0xD5D6, False, 'w'), '7C3F': (0x0AB9, 0x7C3F, False, ''), '95B3': (0x0AB9, 0x95B3, True, 'w'),
    '052F': (0x232A, 0x052F, True, 'wwww'), '034B': (0x24BC, 0x034B, True, 'wwww'), '0F8B': (0x232A, 0x0F8B, True, 'www'), '1AE2': (0x0AB9, 0x1AE2, True, 'www'),
    '00D6': (0x0AB9, 0x00D6, False, 'ww'), '1C7E': (0x0AB9, 0x1C7E, False, 'w'), '1CA1': (0x0AB9, 0x1CA1, True, 'ww'), '57E3': (0x0AB9, 0x57E3, False, 'ww'),
    '7A02': (0x0AB9, 0x7A02, False, ''), '048C': (0x24BC, 0x048C, True, 'wwwww'),
}
ENTRIES = {     # name: (offset, 'n' near with the parent's frame pointer, 'p' near with no argument)
    '7E73': (0x7E73, 'p'), '7EBE': (0x7EBE, 'p'), '88DA': (0x88DA, 'p'), '8256': (0x8256, 'n'), '8354': (0x8354, 'n'), '95D1': (0x95D1, 'p'),
}
FRAME = 0xB000                       # the frame pointer the nested routines are given (the stack segment)
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, [f'seg_0AB9_{n:02d}.asm' for n in (13, 14, 15)]))
        _IMAGE.update(T256.listing_bytes(0x24BC, ['seg_24BC_01.asm']))      # `24BC:0203` runs as the listing has it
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
        self.calls.append((name,) + tuple(words))
        script = self.rets.get(name)
        uc.reg_write(X.UC_X86_REG_AX, script.pop(0) if script else 0)
        writes = self.effects.get(name)
        for off, value in (writes.pop(0) if writes else ()):
            uc.mem_write(DS_SEG * 16 + off, bytes([value & 0xFF]))

    def run(self, name, regions=None, frame=b'', rows15=b'', rets=None, effects=None, ax0=0xBEEF, max_steps=200000):
        """`regions` {DS offset: bytes} of REGIONS' windows, `frame` the 0x90 bytes of the parent's frame (`FRAME - 0x80`), `rows15` the 15-byte rows `DS:D7BE` points at; `rets` {stub: [AX values]},
        `effects` {stub: [[(DS offset, byte), ...] per call]}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.rets = [], {k: list(v) for k, v in (rets or {}).items()}
        self.effects = {k: [list(w) for w in v] for k, v in (effects or {}).items()}
        ds = DS_SEG * 16
        uc.mem_write(ds + TABLE[0], T256.data_bytes(*TABLE))
        for lo, size in REGIONS.items():
            uc.mem_write(ds + lo, bytes((regions or {}).get(lo, bytes(size))))
        for off, seg in ((0xD7BA, ROWS_SEG), (0xD7BE, ROWS15_SEG)):
            uc.mem_write(ds + off, (0).to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
        uc.mem_write(ROWS_SEG * 16, bytes(ROWS_SIZE))
        uc.mem_write(ROWS15_SEG * 16, bytes(rows15).ljust(ROWS_SIZE, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        uc.mem_write(stack_lo + FRAME - FRAME_LOW, bytes(frame).ljust(FRAME_LOW + FRAME_HIGH, b'\0'))
        offset, kind = ENTRIES[name]
        sp = 0xFFF0
        words = [FRAME] if kind == 'n' else []
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, word.to_bytes(2, 'little'))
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
        return {'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'calls': self.calls,
                'frame': bytes(uc.mem_read(stack_lo + FRAME - FRAME_LOW, FRAME_LOW + FRAME_HIGH)),
                'rows15': bytes(uc.mem_read(ROWS15_SEG * 16, ROWS_SIZE))[:len(rows15)],
                'regions': {lo: bytes(uc.mem_read(ds + lo, size)) for lo, size in REGIONS.items()}}
