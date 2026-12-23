"""T324 (from T320's harness): the new game's order: the program entry `0000:0000` (its calls, the opening question `1B55:0CF2`, then for a new game `232A:0085`, the builder `01EF:3CDA` and `0006:0B57`, then the weekly loop `0006:1B52` and the
halt), run as machine code (as in T256 to T306: rebuilt from the committed listings).

The entry, `3CDA` and `0B57` run as the listing has them, with the runtime's `24BC:0222` (a fill) and `26C9:0A12` (a move). Everything else is replaced by a `ret n`/`retf n` at its entry that Python watches (the stubs'
names are `SEG:ADDR`): it records the arguments (in the order pushed) and answers 0, except `1B55:0CF2` (the opening question: AL from the script, 0 for a new game) and the halt `26C9:0116` (it records AX and stops the run).
The whole data segment (64 KiB) and the regions the far pointers of the data segment point at are rewritten before each run and read back after it.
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


T256 = _load('t279_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REGIONS = {         # name: (segment, size, the offset the data segment's far pointer holds, the data segment's offset of that pointer): every region lies above the data segment (linear 0x38640)
    'table': (0x5401, 0x4000, 0x14, 0xD7D2),       # the game record
    'teams': (0x4C00, 0x4400, 0x100, 0xD7C2),      # 0x3E-byte team records
    'cal': (0x6000, 0xC000, 0x100, 0xD7CA),        # the calendar (0xAE bytes a club)
    'keys': (0x6D00, 0x1000, 0x10, 0xD7B6),        # the sort key of each club
}
DS_SIZE = 0x10000
FP = 0xE000
FRAME_BASE, FRAME_SIZE = FP - 0x20, 0x40
BP = 0xFFE8                                         # the browser's frame pointer (the stack is the harness's: argument, far return, saved bp)
STUBS = {           # (segment, offset): (name, the bytes it pops, the words read off the stack, far)
    (0x01EF, 0x49EE): ('01EF:49EE', 2, 1, True), (0x1B55, 0x0E7A): ('1B55:0E7A', 2, 1, True), (0x0AB9, 0x9702): ('0AB9:9702', 4, 2, True), (0x06E8, 0x1E98): ('06E8:1E98', 2, 1, True),
    (0x232A, 0x052F): ('232A:052F', 8, 4, True), (0x232A, 0x0203): ('232A:0203', 6, 3, True), (0x26C9, 0x0A12): ('26C9:0A12', 10, 5, True), (0x232A, 0x099B): ('232A:099B', 0, 0, True),
    (0x26C9, 0x1986): ('26C9:1986', 2, 1, True), (0x232A, 0x0EC4): ('232A:0EC4', 6, 3, True), (0x1B55, 0x4119): ('1B55:4119', 2, 1, True), (0x1B55, 0x3108): ('1B55:3108', 0, 0, True),
    (0x0AB9, 0xAD43): ('0AB9:AD43', 6, 3, True), (0x01EF, 0x0F98): ('01EF:0F98', 2, 1, True), (0x1B55, 0x1B8E): ('1B55:1B8E', 2, 1, True), (0x232A, 0x07C9): ('232A:07C9', 4, 2, True),
    (0x232A, 0x041B): ('232A:041B', 14, 7, True), (0x232A, 0x0098): ('232A:0098', 6, 3, True),
    (0x0006, 0x0112): ('0006:0112', 0, 0, False), (0x0006, 0x01D0): ('0006:01D0', 2, 1, False), (0x0006, 0x02CA): ('0006:02CA', 2, 1, False),
}
ENTRIES = {         # name: (segment, offset, far, the arguments in the order pushed: 'W' a word)
    'BROWSER': (0x0006, 0x07A1, True, ['W']),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x0006, ['seg_0006_01.asm']))
        _IMAGE.update(T256.listing_bytes(0x24BC, ['seg_24BC_01.asm']))
        _IMAGE['data'] = T256.data_bytes(0, DS_SIZE)
    return _IMAGE


def initial_data():
    """The initialised data of the data segment (the listing's hex), 64 KiB."""
    return bytearray(image()['data'])


def with_pointers(ds):
    """The data segment with the far pointers of the regions set (the harness writes them before each run: the model's copy carries them too)."""
    ds = bytearray(ds)
    for seg, _, off, at in REGIONS.values():
        if at is not None:
            ds[at:at + 4] = off.to_bytes(2, 'little') + seg.to_bytes(2, 'little')
    return ds


class Helpers:
    def __init__(self):
        data = {a: b for a, b in image().items() if a != 'data'}
        self.runs = []
        for a in sorted(data):
            if self.runs and self.runs[-1][0] + len(self.runs[-1][1]) == a:
                self.runs[-1][1].append(data[a])
            else:
                self.runs.append((a, bytearray([data[a]])))
        self.image = data
        self.uc = None

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        self.at = {}
        for (seg, off), (name, pops, count, far) in STUBS.items():
            address = seg * 16 + off
            uc.mem_write(address, (b'\xca' if far else b'\xc2') + pops.to_bytes(2, 'little') if pops else (b'\xcb' if far else b'\xc3'))
            self.at[address] = (name, count, 4 if far else 2)
        for address in self.at:                             # at the stubs' entries only (a hook on every instruction is slow)
            uc.hook_add(unicorn.UC_HOOK_CODE, self._hook, begin=address, end=address)
        return uc

    def _hook(self, uc, address, size, user):
        if address in self.at:
            name, count, skip = self.at[address]
            sp = uc.reg_read(X.UC_X86_REG_SP)
            words = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + skip + 2 * i, 2), 'little') for i in range(count)]      # the lowest address first: the last pushed
            call = (name, *reversed(words))
            queue = self.script.get(name, [])
            ax = (queue.pop(0) if queue else (1 if name == '232A:099B' else 0)) & 0xFFFF       # a key reader with no key left ends the browser (the key 1)
            if name == '232A:099B':                          # the key reader leaves the next key in `DS:DE88`; its own AX is 0
                uc.mem_write(DS_SEG * 16 + 0xDE88, bytes([ax & 0xFF]))
                ax = 0
            if name == '232A:0EC4':                          # moves the cursor byte the pointer gives: the harness writes the next scripted byte there
                uc.mem_write(words[2] * 16 + words[1], bytes([ax & 0xFF]))
                ax = 0
            self.calls.append(call)
            uc.reg_write(X.UC_X86_REG_AX, ax)

    def _tramp(self, seg, far, offset):
        """A place in the segment (free of the listing's bytes) for the instruction that calls the routine and the `hlt` after it."""
        for t in range(0x0800, 0xE000, 0x10):
            base = seg * 16 + t
            if base + 8 <= DS_SEG * 16 and not any(base + i in self.image or any(a <= base + i < a + 4 for a in self.at) for i in range(8)):
                return t
        raise RuntimeError('no place')

    def run(self, name, args=(), ds=None, regions=None, script=None, frame=None, ax=0xBEEF, max_steps=2000000):
        """`args` the words in the order pushed (a far pointer as a pair), `ds` the 64 KiB data segment, `regions` {name: bytes} (REGIONS), `script` {stub: [answers]}, `frame` the 64 bytes from `FP - 0x20`, `ax` the value of AX at the entry."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.script, self.halted = [], {k: list(v) for k, v in (script or {}).items()}, False
        uc.mem_write(DS_SEG * 16, bytes(with_pointers(ds)))
        regions = regions or {}
        for key, (seg, size, _, _) in REGIONS.items():
            uc.mem_write(seg * 16, bytes(regions.get(key, b'')).ljust(size, b'\0'))
        seg, offset, far, spec = ENTRIES[name]
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        uc.mem_write(stack_lo + FRAME_BASE, bytes(frame or bytes(FRAME_SIZE)).ljust(FRAME_SIZE, b'\0'))
        sp = 0xFFF0
        words, given = [], list(args)
        for kind in spec:
            if kind == 'M':
                words += list(given.pop(0))                  # (segment, offset): the segment is pushed first
            elif kind == 'F':
                words.append(FP)
            else:
                words.append(given.pop(0))
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        t0 = self._tramp(seg, far, offset)
        t = seg * 16 + t0
        if far:
            uc.mem_write(t, b'\x9a' + offset.to_bytes(2, 'little') + seg.to_bytes(2, 'little') + b'\xf4')
            end = t + 5
        else:
            rel = (offset - (t0 + 3)) & 0xFFFF
            uc.mem_write(t, b'\xe8' + rel.to_bytes(2, 'little') + b'\xf4')
            end = t + 3
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, 0), (X.UC_X86_REG_AX, ax), (X.UC_X86_REG_DX, 0xDEAD)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(t, end, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if not self.halted and (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (seg, end - seg * 16):
            return {'error': 'did not return'}
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'balanced': self.halted or uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'halted': self.halted, 'calls': list(self.calls),
                'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE)), 'regions': {key: bytes(uc.mem_read(seg_ * 16, size)) for key, (seg_, size, _, _) in REGIONS.items()},
                'frame': bytes(uc.mem_read(stack_lo + FRAME_BASE, FRAME_SIZE))}


def pointer(words):
    """A far pointer read off the stack (offset, segment) as the name the model uses."""
    off, seg = words
    return ('ds', off) if seg == DS_SEG else ('ss',) if seg == SS_SEG else ('?', seg, off)
