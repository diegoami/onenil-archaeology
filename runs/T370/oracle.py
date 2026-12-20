"""T370: three small routines of segment 0AB9 (`8663` a record's set-up, `9FD0` a list of eleven names, `A8A0` a pass over a list of words in the parent's frame), run as machine code (as in T256 to T366:
rebuilt from the committed listings)

Every routine that is not one of the three is replaced by a `ret n` / `retf n` at its entry that Python watches (`STUBS`): it records the stack words it pops (in the order pushed), answers from a script
(the value in AX). The far routines `8663` and `9FD0` are entered by a far call, `A8A0` by a near call. The memory the routines reach through far pointers (the record `8663` sets up, the table of words
`9FD0` lists, the table of words `A8A0` runs through, the 8-byte rows `DS:D7BA`) is the harness's own, above the data segment's end (linear 0x38640); the parent's frame `A8A0` reads is in the stack segment.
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


T256 = _load('t370_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEG = 0x0AB9
TRAMPOLINE = 0xFE00
TABLE_SIZE = 0x2000
REGIONS = {0x0D20: 0x20, 0x0D56: 0x2, 0xCCE0: 0x360, 0xD040: 0x140, 0xD180: 0x63A, 0xD7BE: 0x1722}      # the data segment's bytes the routines read or write (DS offset: size)
REC_SEG, WORDS_SEG, ROWS_SEG = 0x3A00, 0x3C00, 0x3E00      # the harness's record (`8663`'s pointer), word tables (`9FD0`'s and `A8A0`'s pointers) and the 8-byte rows `DS:D7BA` points at
FRAME = 0, 0x10      # the parent's frame `A8A0` reads: the bytes from its pointer up
# name: (segment, offset, far return, the words popped in the order pushed: 'w' a word, 'b' a byte pushed from AL (the stub logs its low byte))
STUBS = {
    '8599': (0x0AB9, 0x8599, True, 'www'), '0000': (0x0AB9, 0x0000, False, 'w'), '1CBB': (0x0AB9, 0x1CBB, True, 'ww'), '052F': (0x232A, 0x052F, True, 'wwww'), '1FF1': (0x1B55, 0x1FF1, True, 'www'),
    '0B76': (0x1998, 0x0B76, True, ''), '4F89': (0x1B55, 0x4F89, True, 'w'),
}
ENTRIES = {'8663': (0x8663, 3, True), '9FD0': (0x9FD0, 2, True), 'A8A0': (0xA8A0, 1, False)}      # name: (offset, the number of words pushed, far return)
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, [f'seg_0AB9_{n:02d}.asm' for n in (14, 15, 16)]))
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

    def run(self, name, args=(), regions=None, frame=b'', record=b'', words=b'', rows8=b'', rets=None, ax0=0xBEEF, max_steps=400000):
        """`args` the words pushed, `regions` {DS offset: bytes} of REGIONS' windows, `frame` the parent's frame bytes (FRAME) at the pointer `A8A0` is given, `record` / `words` / `rows8` the memory at
        REC_SEG / WORDS_SEG / ROWS_SEG (the last is what `DS:D7BA` points at); `rets` {stub: [AX values]}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.rets = [], {k: list(v) for k, v in (rets or {}).items()}
        ds = DS_SEG * 16
        for lo, size in REGIONS.items():
            uc.mem_write(ds + lo, bytes((regions or {}).get(lo, bytes(size))))
        uc.mem_write(ds + 0xD7BA, (0).to_bytes(2, 'little') + ROWS_SEG.to_bytes(2, 'little'))
        for seg, raw in ((REC_SEG, record), (WORDS_SEG, words), (ROWS_SEG, rows8)):
            uc.mem_write(seg * 16, bytes(raw).ljust(TABLE_SIZE, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        offset, count, far = ENTRIES[name]
        if name == 'A8A0':
            uc.mem_write(stack_lo + args[0] + FRAME[0], bytes(frame).ljust(FRAME[1], b'\0'))
        sp = 0xFFF0
        words = (list(args) + [0] * count)[:count]
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        t = SEG * 16 + TRAMPOLINE
        if far:                                    # a far call to the routine, which ends in `retf n`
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
                'record': bytes(uc.mem_read(REC_SEG * 16, 0x40)),
                'regions': {lo: bytes(uc.mem_read(ds + lo, size)) for lo, size in REGIONS.items()}}
