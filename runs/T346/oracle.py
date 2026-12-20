"""T346: the screen-header routine `0AB9:BBE2` (a nested routine: its one argument is its parent's frame pointer, the parent's locals are read through it), run as machine code (as in T256 to T342:
rebuilt from the committed listing)

Every routine that is not `BBE2` is replaced by a `ret n` / `retf n` at its entry that Python watches (`STUBS`): it records the stack words it pops (in the order pushed; kind 'b' a word pushed from AL with a stale AH:
the low byte is logged), answers from a script (the value in AX, and in DX when `<name>.dx` is scripted). The parent's frame (the bytes around the frame pointer the routine is given) and the tables the routine
reaches through far pointers in the data segment (`DS:D7BA` the 8-byte rows, `D7AA` a byte table) are the harness's own, above the data segment's end (linear 0x38640).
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


T256 = _load('t346_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEG = 0x0AB9
TRAMPOLINE = 0xFE00
ROWS_SEG, TAB_SEG = 0x3A00, 0x3E00      # what `DS:D7BA` (8-byte rows) and `D7AA` (a byte table) point at
TABLE_SIZE = 0x2000
REGIONS = {0x0CB0: 0x110, 0x8708: 0x100, 0xDD58: 0x8}      # the data segment's bytes the routine reads (DS offset: size)
FRAME = 0x10, 0x0C      # the parent's frame the routine reads: the bytes from the frame pointer - 0x10 up to + 0xC
# name: (segment, offset, far return, the words popped in the order pushed: 'w' a word, 'b' a byte pushed from AL (the stub logs its low byte))
STUBS = {
    '052F': (0x232A, 0x052F, True, 'wwww'), '0C6F': (0x26C9, 0x0C6F, True, 'b'), '041B': (0x232A, 0x041B, True, 'wwwwwww'), '44DC': (0x1B55, 0x44DC, True, 'w'),
    '039D': (0x232A, 0x039D, True, 'wwwwww'), 'BB79': (0x0AB9, 0xBB79, False, 'w'), '483C': (0x1B55, 0x483C, True, 'w'), '07C9': (0x232A, 0x07C9, True, 'ww'),
    'BBA8': (0x0AB9, 0xBBA8, False, 'w'), '034B': (0x24BC, 0x034B, True, 'wwww'),
}
ENTRIES = {'BBE2': (0xBBE2, 1)}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, [f'seg_0AB9_{n:02d}.asm' for n in (18,)]))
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
        dx = self.rets.get(name + '.dx')
        uc.reg_write(X.UC_X86_REG_DX, dx.pop(0) if dx else 0)

    def run(self, name, args=(), regions=None, frame=b'', rows8=b'', tab=b'', rets=None, ax0=0xBEEF, max_steps=400000):
        """`args` the words pushed, `regions` {DS offset: bytes} of REGIONS' windows, `frame` the parent's frame bytes (FRAME) around the frame pointer `args[0]`, `rows8` / `tab` the tables `DS:D7BA` / `D7AA` point at; `rets` {stub: [AX values]}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.rets = [], {k: list(v) for k, v in (rets or {}).items()}
        ds = DS_SEG * 16
        for lo, size in REGIONS.items():
            uc.mem_write(ds + lo, bytes((regions or {}).get(lo, bytes(size))))
        for off, seg in ((0xD7BA, ROWS_SEG), (0xD7AA, TAB_SEG)):
            uc.mem_write(ds + off, (0).to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
        uc.mem_write(ROWS_SEG * 16, bytes(rows8).ljust(TABLE_SIZE, b'\0'))
        uc.mem_write(TAB_SEG * 16, bytes(tab).ljust(TABLE_SIZE, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        offset, count = ENTRIES[name]
        uc.mem_write(stack_lo + args[0] - FRAME[0], bytes(frame).ljust(FRAME[0] + FRAME[1], b'\0'))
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
