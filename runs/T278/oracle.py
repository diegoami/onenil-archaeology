"""T278: seven routines of the match engine's action loop and its set-up (`0AB9:47F1`, `4DFF`, `54E2`, `55EF`, `5FAB`, `79ED`, `7CD4`), run as machine code (as in T256 to T275: rebuilt from the committed
listings)

Every routine that is not one of the seven is replaced by a `ret n` / `retf n` at its entry that Python watches (`STUBS`): it records the arguments it was called with and answers from a script (the
value in AX). The seven run as the listing has them, through a `call`/`hlt` trampoline in their segment (`54E2` runs for real where `55EF` calls it, `47F1` where `4DFF` calls it). The far routines take a far
pointer to a 32-byte scene record, `5FAB` its parent's frame pointer (the far pointer at `[frame + 6]`); the harness puts the record at `REC_SEG:REC_OFF` and points `DS:D7BA` (8-byte rows) and `DS:D7D2`
at tables of its own. The stub of `1B55:17F9` writes its scripted answer's low byte into the buffer its far-pointer arguments name (the routine fills a record; the caller reads its first byte).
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


T256 = _load('t278_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEG = 0x0AB9
TRAMPOLINE = 0xFE00
FRAME = 0xB000                       # the frame pointer the nested routines are given; [FRAME + 6] holds the far pointer to the record, in the stack segment
REC_SEG, REC_OFF = 0x3100, 0x0020    # the scene record (32 bytes); the regions lie above the data segment, which ends at linear 0x38640
ROWS_SEG, BANK_SEG = 0x3200, 0x3300  # what `DS:D7BA` (8-byte rows) and `DS:D7D2` point at
TABLE = (0xA338, 0xA33A)
REGIONS = {0x0A80: 0x310, 0xCC00: 0x5E0, 0xD6E0: 0x20}      # the data segment's bytes the routines read or write (DS offset: size)
ROWS_SIZE, BANK_SIZE = 0x400, 0x10
STUBS = {     # name: (segment, offset, far, the arguments in the order pushed: 'w' a word, 'b' a byte pushed from AL (the stub logs its low byte), 'x' a word the callee does not read or the harness's own address)
    '1E4E': (0x0AB9, 0x1E4E, True, 'ww'), '1E28': (0x0AB9, 0x1E28, True, 'bww'), '20F5': (0x0AB9, 0x20F5, True, 'www'), '1AE2': (0x0AB9, 0x1AE2, True, 'www'),
    '076D': (0x232A, 0x076D, True, 'w'), '4794': (0x0AB9, 0x4794, False, 'x'), '3B5A': (0x0AB9, 0x3B5A, True, 'ww'), '0D3F': (0x24BC, 0x0D3F, True, ''),
    '6CCE': (0x0AB9, 0x6CCE, False, 'w'), '3B21': (0x0AB9, 0x3B21, True, 'ww'), '1DB7': (0x0AB9, 0x1DB7, False, 'b'), '6F6E': (0x0AB9, 0x6F6E, True, 'ww'),
    '0B3F': (0x1998, 0x0B3F, True, 'ww'), '04C0': (0x24BC, 0x04C0, True, 'wwww'), '474B': (0x0AB9, 0x474B, False, 'wx'), '2CB4': (0x0AB9, 0x2CB4, False, 'b'),
    '1CD6': (0x0AB9, 0x1CD6, False, ''), '0D1C': (0x24BC, 0x0D1C, True, 'w'), '0273': (0x1998, 0x0273, True, 'ww'), '022B': (0x1998, 0x022B, True, 'w'),
    '17F9': (0x1B55, 0x17F9, True, 'wwwxx'), '537C': (0x0AB9, 0x537C, False, 'x'), '53D7': (0x0AB9, 0x53D7, False, 'x'), '0000': (0x0AB9, 0x0000, False, 'w'),
    '5A06': (0x0AB9, 0x5A06, False, ''), '1F99': (0x0AB9, 0x1F99, True, 'ww'), '215D': (0x0AB9, 0x215D, True, 'ww'), '2CCD': (0x0AB9, 0x2CCD, True, 'wwww'),
    '24EB': (0x0AB9, 0x24EB, True, 'ww'), '1C7E': (0x0AB9, 0x1C7E, False, 'w'), '00D6': (0x1998, 0x00D6, True, 'w'), '57E3': (0x0AB9, 0x57E3, False, 'ww'),
    '4F95': (0x0AB9, 0x4F95, False, ''), '1C1E': (0x0AB9, 0x1C1E, False, 'w'), '7A02': (0x0AB9, 0x7A02, False, ''), '022E': (0x232A, 0x022E, True, ''),
    '1FB6': (0x0AB9, 0x1FB6, True, 'ww'), '4BE5': (0x0AB9, 0x4BE5, False, 'x'),
}
ENTRIES = {     # name: (offset, 'f' far with the far pointer to the record, 'n' near with the parent's frame pointer, 'p' near with no argument)
    '47F1': (0x47F1, 'f'), '4DFF': (0x4DFF, 'f'), '54E2': (0x54E2, 'p'), '55EF': (0x55EF, 'p'), '5FAB': (0x5FAB, 'n'), '79ED': (0x79ED, 'p'), '7CD4': (0x7CD4, 'p'),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, [f'seg_0AB9_{n:02d}.asm' for n in (8, 9, 10, 13)]))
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
        answer = script.pop(0) if script else 0
        if name == '17F9':      # the routine fills the record at the far pointer (segment, offset) given last: the caller reads its first byte
            uc.mem_write(words[3] * 16 + words[4], bytes([answer & 0xFF]))
        uc.reg_write(X.UC_X86_REG_AX, answer)

    def run(self, name, regions=None, record=b'', rows=b'', bank=b'', rets=None, ax0=0xBEEF, max_steps=100000):
        """`regions` {DS offset: bytes} of REGIONS' windows, `record` the 32 bytes at the far pointer, `rows` / `bank` the tables `DS:D7BA` / `D7D2` point at; `rets` {stub: [AX values]}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.rets = [], {k: list(v) for k, v in (rets or {}).items()}
        ds = DS_SEG * 16
        uc.mem_write(ds + TABLE[0], T256.data_bytes(*TABLE))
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
        words = [REC_SEG, REC_OFF] if kind == 'f' else [FRAME] if kind == 'n' else []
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
                'rows': bytes(uc.mem_read(ROWS_SEG * 16, ROWS_SIZE))[:len(rows)],
                'regions': {lo: bytes(uc.mem_read(ds + lo, size)) for lo, size in REGIONS.items()}}
