"""T489: the Turbo Pascal screen unit `245A` (14 routines) run as machine code, as in T256 to T485: rebuilt from the committed listings.

The routines run as the listing has them. The BIOS interrupts they issue (10h video, 16h keyboard, 21h) are caught by a code hook on the `int` instruction: it records the registers the routine gives and sets the registers
the scripted answer gives (`script['10']`, `['16']`, `['21']`: queues of dicts of registers); `26C9:056C`, `0571` and `0116` (the runtime's file calls and halt) are stubbed (arguments recorded). The BIOS data area's byte `0040:006C`
(the timer tick) is read through a memory hook that answers the scripted bytes (`script['tick']`). The data segment (64 KiB) and the BIOS area are rewritten before each run and read back after it.
"""
import importlib.util
import re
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


T256 = _load('t489_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REGIONS = {'records': (None, 0x6000, 0x400), 'bios': (None, 0x0040, 0x100)}     # the text-file records the unit sets up (segment 0x6000) and the BIOS data area (0040:0000)
POINTERS = {}
DS_SIZE = 0x10000
BIOS_SEG = 0x0040                       # DS:A522 holds this: the segment the unit reads the BIOS data area through
STUBS = {(0x26C9, 0x056C): ('056C', 4, 2), (0x26C9, 0x0571): ('0571', 4, 2), (0x26C9, 0x0116): ('0116', 0, 0)}
# name: (segment, offset, kind): near routines return with `ret`, far ones with `retf`
ENTRIES = {'0000': (0x245A, 0x0000, 'near'), '000D': (0x245A, 0x000D, 'far'), '003B': (0x245A, 0x003B, 'near'), '00A3': (0x245A, 0x00A3, 'near'), '00F0': (0x245A, 0x00F0, 'near'),
           '014E': (0x245A, 0x014E, 'near'), '02C6': (0x245A, 0x02C6, 'near'), '031A': (0x245A, 0x031A, 'far'), '033C': (0x245A, 0x033C, 'far'), '039F': (0x245A, 0x039F, 'far'),
           '0482': (0x245A, 0x0482, 'near'), '0489': (0x245A, 0x0489, 'near'), '04E2': (0x245A, 0x04E2, 'near'), '0503': (0x245A, 0x0503, 'near'), '050A': (0x245A, 0x050A, 'near'),
           '0614': (0x245A, 0x0614, 'near')}
REGS = ('ax', 'bx', 'cx', 'dx', 'si', 'di', 'bp', 'es')
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x245A, ['seg_245A_01.asm']))
        _IMAGE['data'] = T256.data_bytes(0, DS_SIZE)
    return _IMAGE


def initial_data():
    return bytearray(image()['data'])


def with_pointers(ds):
    ds = bytearray(ds)
    for offset, seg in POINTERS.items():
        ds[offset:offset + 4] = (0).to_bytes(2, 'little') + seg.to_bytes(2, 'little')
    return ds


class Helpers:
    def __init__(self):
        self.runs = []
        data = {a: b for a, b in image().items() if a != 'data'}
        for a in sorted(data):
            if self.runs and self.runs[-1][0] + len(self.runs[-1][1]) == a:
                self.runs[-1][1].append(data[a])
            else:
                self.runs.append((a, bytearray([data[a]])))
        self.uc = None

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        self.at = {}
        for (seg, off), (name, pops, count) in STUBS.items():
            uc.mem_write(seg * 16 + off, b'\xca' + pops.to_bytes(2, 'little'))
            self.at[seg * 16 + off] = (name, count)
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        uc.hook_add(unicorn.UC_HOOK_INTR, self._intr)
        uc.hook_add(unicorn.UC_HOOK_MEM_READ, self._tick, begin=BIOS_SEG * 16 + 0x6C, end=BIOS_SEG * 16 + 0x6C)
        return uc

    def _regs(self, uc):
        return {k: uc.reg_read(getattr(X, f'UC_X86_REG_{k.upper()}')) & 0xFFFF for k in REGS + ('ds',)}

    def _hook(self, uc, address, size, user):
        if address in self.at:
            name, count = self.at[address]
            sp = uc.reg_read(X.UC_X86_REG_SP)
            w = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + 4 + 2 * i, 2), 'little') for i in range(count)]
            self.calls.append((name, *w, uc.reg_read(X.UC_X86_REG_AX) & 0xFFFF) if name == '0116' else (name, *w))

    def _intr(self, uc, intno, user):
        if intno == 0:                                  # a divide error: the run-time's error 200 on a fast machine
            self.fault = 'divide error'
            uc.emu_stop()
            return
        key = f'{intno:02X}'
        regs = self._regs(uc)
        self.calls.append(('int', intno, regs['ax'], regs['bx'], regs['cx'], regs['dx'], regs['ds'], regs['es']))
        queue = self.script.get(key, [])
        if not queue:
            self.exhausted = True
            uc.emu_stop()
            return
        for k, v in queue.pop(0).items():
            if k == 'zf':                               # the zero flag the BIOS call leaves (the keyboard status call: 1 = no key)
                flags = uc.reg_read(X.UC_X86_REG_EFLAGS)
                uc.reg_write(X.UC_X86_REG_EFLAGS, (flags | 0x40) if v else (flags & ~0x40))
            else:
                uc.reg_write(getattr(X, f'UC_X86_REG_{k.upper()}'), v & 0xFFFF)

    def _tick(self, uc, access, address, size, value, user):
        queue = self.script.get('tick', [])
        self.ticks += 1
        if queue:
            head = queue[0]
            if isinstance(head, int):
                queue.pop(0)
                uc.mem_write(address, bytes([head & 0xFF]))
            else:                                    # (byte, n): the byte for the next n reads
                uc.mem_write(address, bytes([head[0] & 0xFF]))
                if head[1] <= 1:
                    queue.pop(0)
                else:
                    queue[0] = (head[0], head[1] - 1)

    def run(self, name, regs=None, args=(), ds=None, regions=None, script=None, max_steps=40000000):
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.script, self.exhausted, self.ticks, self.fault = [], {k: list(v) for k, v in (script or {}).items()}, False, 0, None
        uc.mem_write(DS_SEG * 16, bytes(ds))
        for key, (off, seg, size) in REGIONS.items():
            uc.mem_write(seg * 16, bytes((regions or {}).get(key, b'')).ljust(size, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        seg, offset, kind = ENTRIES[name]
        sp = 0xFFF0
        for word in args:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        if kind == 'far':
            sp -= 2
            uc.mem_write(stack_lo + sp, seg.to_bytes(2, 'little'))
        sp -= 2
        uc.mem_write(stack_lo + sp, (0xFFFF).to_bytes(2, 'little'))
        init = {'ax': 0xBEEF, 'bx': 0xB0B0, 'cx': 0xC1C1, 'dx': 0xDEAD, 'si': 0x5151, 'di': 0xD1D1, 'bp': 0xE000, 'es': DS_SEG, **(regs or {})}
        for k, v in init.items():
            uc.reg_write(getattr(X, f'UC_X86_REG_{k.upper()}'), v)
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_CS, seg)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(seg * 16 + offset, seg * 16 + 0xFFFF, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if self.fault:
            self.uc = None                              # the machine is rebuilt: Unicorn keeps the pending exception
            return {'error': self.fault}
        if self.exhausted:
            return {'error': 'script ran out'}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (seg, 0xFFFF) or uc.reg_read(X.UC_X86_REG_DS) != DS_SEG:
            return {'error': 'did not return'}
        out = self._regs(uc)
        out['flags'] = uc.reg_read(X.UC_X86_REG_EFLAGS) & 0x8D5          # CF, PF, AF, ZF, SF, OF
        return {'regs': out, 'popped': uc.reg_read(X.UC_X86_REG_SP) - start, 'calls': list(self.calls),
                'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE)), 'regions': {k: bytes(uc.mem_read(seg_ * 16, size)) for k, (off_, seg_, size) in REGIONS.items()}, 'exhausted': self.exhausted}
