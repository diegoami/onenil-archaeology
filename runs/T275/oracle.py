"""T275: ten routines of the match engine's action loop (`0AB9:4180`, `4218`, `4416`, `4613`, `4665`, `46D4`, `4794`, `4B6B`, `4E5C`, `537C`), run as machine code (as in T256 to T272: rebuilt from the
committed listings)

Every routine that is not one of the ten is replaced by a `ret n` / `retf n` at its entry that Python watches (`STUBS`): it records the arguments it was called with and answers from a script
(the value in AX). The ten run as the listing has them, through a `call`/`hlt` trampoline in their segment (`4665` runs for real where `46D4` calls it). The nested routines take their parent's frame
pointer: `FRAME1`, whose word `[FRAME1 + 4]` is `FRAME2` and whose far pointer at `[FRAME1 + 6]` (one level) and at `[FRAME2 + 6]` (two levels) is the scene record the harness puts at `REC_SEG:REC_OFF`.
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


T256 = _load('t275_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEG = 0x0AB9
TRAMPOLINE = 0xFE00
FRAME1, FRAME2 = 0xB100, 0xB000      # the frame pointers of the nested routines (the stack segment): [FRAME1 + 4] = FRAME2, the far pointer to the record at [FRAME1 + 6] and [FRAME2 + 6]
REC_SEG, REC_OFF = 0x3100, 0x0020    # the scene record (32 bytes); the regions lie above the data segment, which ends at linear 0x38640
REGIONS = {0x0A80: 0x310, 0xCF40: 0x2A0}      # the data segment's bytes the routines read or write (DS offset: size)
TABLE = (0xA338, 0xA33A)
STUBS = {     # name: (segment, offset, far, the arguments in the order pushed: 'w' a word, 'b' a byte pushed from AL (the stub logs its low byte), 'x' a word the callee does not read)
    '0000': (0x0AB9, 0x0000, False, 'w'), '1E4E': (0x0AB9, 0x1E4E, True, 'ww'), '20F5': (0x0AB9, 0x20F5, True, 'www'), '2129': (0x0AB9, 0x2129, True, 'www'),
    '1A4C': (0x0AB9, 0x1A4C, True, 'www'), '1AE2': (0x0AB9, 0x1AE2, True, 'www'), '1F33': (0x0AB9, 0x1F33, True, 'ww'), '40C3': (0x0AB9, 0x40C3, False, 'x'),
    '3B5A': (0x0AB9, 0x3B5A, True, 'ww'), '6CCE': (0x0AB9, 0x6CCE, False, 'w'), '6F6E': (0x0AB9, 0x6F6E, True, 'ww'), '474B': (0x0AB9, 0x474B, False, 'wx'),
    '3B21': (0x0AB9, 0x3B21, True, 'ww'), '2FAA': (0x0AB9, 0x2FAA, True, 'www'), '4B14': (0x0AB9, 0x4B14, True, 'ww'), '4AB1': (0x0AB9, 0x4AB1, True, 'ww'),
    '4B4C': (0x0AB9, 0x4B4C, False, 'x'), '1DB7': (0x0AB9, 0x1DB7, False, 'b'), '6B2F': (0x0AB9, 0x6B2F, False, ''), '1CD6': (0x0AB9, 0x1CD6, False, ''),
    '1D3A': (0x0AB9, 0x1D3A, False, ''), '1C7E': (0x0AB9, 0x1C7E, False, 'w'), '6D83': (0x0AB9, 0x6D83, False, ''), '6DC0': (0x0AB9, 0x6DC0, False, ''),
    '5A81': (0x0AB9, 0x5A81, False, 'bw'), '04C0': (0x24BC, 0x04C0, True, 'wwww'), '0D1C': (0x24BC, 0x0D1C, True, 'w'), '0D3F': (0x24BC, 0x0D3F, True, ''),
    '076D': (0x232A, 0x076D, True, 'w'),
}
ENTRIES = {     # name: (offset, the arguments in the order pushed: 'w' a word, 'F' the frame pointer FRAME1, 'P' the far pointer to the record (far call))
    '4180': (0x4180, 'F'), '4218': (0x4218, 'F'), '4416': (0x4416, 'F'), '4613': (0x4613, 'P'), '4665': (0x4665, 'wF'), '46D4': (0x46D4, ''), '4794': (0x4794, 'F'),
    '4B6B': (0x4B6B, 'F'), '4E5C': (0x4E5C, ''), '537C': (0x537C, 'w'),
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
        self.calls.append((name,) + tuple(0 if k == 'x' else w & 0xFF if k == 'b' else w for w, k in zip(words, kinds)))
        script = self.rets.get(name)
        uc.reg_write(X.UC_X86_REG_AX, script.pop(0) if script else 0)

    def run(self, name, args=(), regions=None, record=b'', rets=None, ax0=0xBEEF, max_steps=100000):
        """`args` the words (those of the `w` entries), `regions` {DS offset: bytes} of REGIONS' windows, `record` the 32 bytes at the far pointer; `rets` {stub: [AX values]}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.rets = [], {k: list(v) for k, v in (rets or {}).items()}
        ds = DS_SEG * 16
        uc.mem_write(ds + TABLE[0], T256.data_bytes(*TABLE))
        for lo, size in REGIONS.items():
            uc.mem_write(ds + lo, bytes((regions or {}).get(lo, bytes(size))))
        uc.mem_write(linear(REC_SEG, REC_OFF), bytes(record).ljust(0x20, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        ptr = REC_OFF.to_bytes(2, 'little') + REC_SEG.to_bytes(2, 'little')
        uc.mem_write(stack_lo + FRAME2 + 6, ptr)
        uc.mem_write(stack_lo + FRAME1 + 4, FRAME2.to_bytes(2, 'little') + ptr)
        offset, kinds = ENTRIES[name]
        sp = 0xFFF0
        given, words = list(args), []
        for kind in kinds:
            words += [REC_SEG, REC_OFF] if kind == 'P' else [FRAME1 if kind == 'F' else given.pop(0)]
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        t = SEG * 16 + TRAMPOLINE
        if 'P' in kinds:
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
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'calls': self.calls,
                'record': bytes(uc.mem_read(linear(REC_SEG, REC_OFF), 0x20)), 'flag': bytes(uc.mem_read(stack_lo + FRAME1 - 1, 1))[0],
                'regions': {lo: bytes(uc.mem_read(ds + lo, size)) for lo, size in REGIONS.items()}}
