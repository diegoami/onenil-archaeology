"""T322: the cup tail `0AB9:E87A` (for each club of the cup list, the call of the week step `1B55:73D5` when the club's fixture of the week is of the week's kind) and the week step `73D5`
(the dispatch by the bank's byte to the finals' winner `72D6`), run as machine code (as in T256 to T313: rebuilt from the committed listings)

Every routine that is not one of the two is replaced by a `ret n` / `retf n` at its entry that Python watches (`STUBS`): it records the stack words it pops (in the order pushed) and answers from a
script. `E87A` is a nested routine: its one argument is the parent's frame pointer, and it reads the parent's week from `ss:[parent + 6]`: the harness makes a parent frame in the stack segment
(`PARENT`) holding the week.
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


T256 = _load('t322_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEG = 0x0AB9
TRAMPOLINE = 0xFE00
TABLE_SEG, BANK_SEG = 0x3E00, 0x3D00          # what `DS:D7CA` (the table of 0xAE-byte rows) and `DS:D7D2` (the bank) point at
TABLE_SIZE = 0x500
BANK_SIZE = 0x10
PARENT = 0xFF00                                # the parent's frame pointer E87A is given: its week word is at PARENT + 6
REGIONS = {0x0A80: 0x310, 0xD4F0: 0x150, 0xD680: 0x10}      # the data segment's bytes the routines read (DS offset: size)
# name: (segment, offset, far return, the words popped in the order pushed)
STUBS = {'72D6': (0x1B55, 0x72D6, False, 'wwww')}
# the routines run for real, entered from the trampoline: name: (offset, the number of words pushed, far return)
ENTRIES = {'E87A': (0xE87A, 1, False), '73D5': (0x73D5, 2, True)}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, ['seg_0AB9_22.asm']))
        _IMAGE.update(T256.listing_bytes(0x1B55, ['seg_1B55_11.asm']))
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

    def run(self, name, args=(), regions=None, table=b'', bank=b'', rets=None, week=0, ax0=0xBEEF, max_steps=400000):
        """`args` the words pushed, `regions` {DS offset: bytes} of REGIONS' windows, `table` / `bank` what `DS:D7CA` / `D7D2` point at; `rets` {stub: [AX values]} (`name.dx`: DX values);
        `week` the word at the parent's frame + 6."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.rets = [], {k: list(v) for k, v in (rets or {}).items()}
        ds = DS_SEG * 16
        for lo, size in REGIONS.items():
            uc.mem_write(ds + lo, bytes((regions or {}).get(lo, bytes(size))))
        for off, seg in ((0xD7CA, TABLE_SEG), (0xD7D2, BANK_SEG)):
            uc.mem_write(ds + off, (0).to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
        uc.mem_write(TABLE_SEG * 16, bytes(table).ljust(TABLE_SIZE, b'\0'))
        uc.mem_write(BANK_SEG * 16, bytes(bank).ljust(BANK_SIZE, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        uc.mem_write(stack_lo + PARENT + 6, (week & 0xFFFF).to_bytes(2, 'little'))
        offset, count, far = ENTRIES[name]
        sp = 0xFFF0
        words = (list(args) + [0] * count)[:count]
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        t = SEG * 16 + TRAMPOLINE
        if far:                                    # a far call to the segment 1B55
            uc.mem_write(t, b'\x9a' + offset.to_bytes(2, 'little') + (0x1B55).to_bytes(2, 'little') + b'\xf4')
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
                'regions': {lo: bytes(uc.mem_read(ds + lo, size)) for lo, size in REGIONS.items()}}
