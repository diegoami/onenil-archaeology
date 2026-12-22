"""T382: the release pay-off `0AB9:A0A4(list, index)` (a player leaves a club: the notice, the pay-off asked of the chairman, the posting into the pending contracts), run as machine code (as in T256 to T378:
rebuilt from the committed listing)

Every routine that is not `A0A4` is replaced by a `ret n` / `retf n` at its entry that Python watches (`STUBS`): it records the stack words it pops (in the order pushed), answers from a script (the value in
AX, and in DX when `<name>.dx` is scripted); the routine `26C9:0A2A` takes its arguments in registers: the stub logs AX, BX, CX and DX at the call. The tables the routine reaches through far pointers
(the list of players it is given, `DS:D7BE` the 15-byte rows, `D7BA` the 8-byte rows, `D7D2` a record, `D7C2` the 62-byte club rows, `DCC4` the 0x5E-byte records of the pending contracts) are the harness's own,
above the data segment's end (linear 0x38640); the club rows and the pending contracts are written.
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


T256 = _load('t382_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEG = 0x0AB9
TRAMPOLINE = 0xFE00
TABLE_SIZE = 0x2000
REGIONS = {0xDCB0: 0x14, 0xDCC8: 0x38}      # the data segment's bytes the routine reads (DS offset: size)
TABLE_SIZE = 0x2000
LIST_SEG, ROWS15_SEG, ROWS8_SEG, REC_SEG, CLUBS_SEG, PENDING_SEG = 0x3A00, 0x3C00, 0x3E00, 0x4000, 0x4200, 0x4400      # the harness's list and what `DS:D7BE`, `D7BA`, `D7D2`, `D7C2`, `DCC4` point at
# name: (segment, offset, far return, the words popped in the order pushed: 'w' a word, 'b' a byte pushed from AL (the stub logs its low byte))
STUBS = {
    '0098': (0x232A, 0x0098, True, 'www'), '0B53': (0x26C9, 0x0B53, True, 'ww'), '44DC': (0x1B55, 0x44DC, True, 'w'), '0BD2': (0x26C9, 0x0BD2, True, 'ww'), '06E5': (0x232A, 0x06E5, True, 'ww'),
    '483C': (0x1B55, 0x483C, True, 'w'), '0A2A': (0x26C9, 0x0A2A, True, 'R'), '07C9': (0x232A, 0x07C9, True, 'ww'), '3875': (0x1B55, 0x3875, True, 'www'), '6447': (0x1B55, 0x6447, True, 'wwwww'),
    '67BD': (0x1B55, 0x67BD, True, 'www'),
}
ENTRIES = {'A0A4': (0xA0A4, 3)}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, [f'seg_0AB9_{n:02d}.asm' for n in (16,)]))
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
            n = 0 if kinds == 'R' else 2 * len(kinds)
            uc.mem_write(linear(s, o), (b'\xca' if far else b'\xc2') + n.to_bytes(2, 'little') if n else (b'\xcb' if far else b'\xc3'))
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        return uc

    def _hook(self, uc, address, size, user):
        name = self.at.get(address)
        if name is None:
            return
        _s, _o, far, kinds = STUBS[name]
        sp = uc.reg_read(X.UC_X86_REG_SP) + (4 if far else 2)
        if kinds == 'R':                      # the arguments are in registers
            self.calls.append((name,) + tuple(uc.reg_read(r) for r in (X.UC_X86_REG_AX, X.UC_X86_REG_BX, X.UC_X86_REG_CX, X.UC_X86_REG_DX)))
            script = self.rets.get(name)
            uc.reg_write(X.UC_X86_REG_AX, script.pop(0) if script else 0)
            dx = self.rets.get(name + '.dx')
            uc.reg_write(X.UC_X86_REG_DX, dx.pop(0) if dx else 0)
            return
        words = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + 2 * i, 2), 'little') for i in range(len(kinds))][::-1]      # in the order pushed
        self.calls.append((name,) + tuple(0 if k == 'x' else w & 0xFF if k == 'b' else w for w, k in zip(words, kinds)))
        script = self.rets.get(name)
        uc.reg_write(X.UC_X86_REG_AX, script.pop(0) if script else 0)
        dx = self.rets.get(name + '.dx')
        uc.reg_write(X.UC_X86_REG_DX, dx.pop(0) if dx else 0)

    def run(self, name, args=(), regions=None, tables=None, rets=None, ax0=0xBEEF, max_steps=400000):
        """`args` the words pushed, `regions` {DS offset: bytes} of REGIONS' windows, `tables` {segment: bytes} the memory at the harness's segments (LIST_SEG ...); `rets` {stub: [AX values]} (and `<stub>.dx`)."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.rets = [], {k: list(v) for k, v in (rets or {}).items()}
        ds = DS_SEG * 16
        for lo, size in REGIONS.items():
            uc.mem_write(ds + lo, bytes((regions or {}).get(lo, bytes(size))))
        for off, seg in ((0xD7BE, ROWS15_SEG), (0xD7BA, ROWS8_SEG), (0xD7D2, REC_SEG), (0xD7C2, CLUBS_SEG), (0xDCC4, PENDING_SEG)):
            uc.mem_write(ds + off, (0).to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
        for seg in (LIST_SEG, ROWS15_SEG, ROWS8_SEG, REC_SEG, CLUBS_SEG, PENDING_SEG):
            uc.mem_write(seg * 16, bytes((tables or {}).get(seg, b'')).ljust(TABLE_SIZE, b'\0'))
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
                'regions': {lo: bytes(uc.mem_read(ds + lo, size)) for lo, size in REGIONS.items()},
                'clubs': bytes(uc.mem_read(CLUBS_SEG * 16, 0x1000)), 'pending': bytes(uc.mem_read(PENDING_SEG * 16, 0x1000))}
