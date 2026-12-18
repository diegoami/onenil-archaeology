"""T279: the squad routines `0AB9:BB79`, `BBA8`, `C056` and `1B55:5975`, `59C1` (two attribute painters, a message screen, a count of marked players), run as machine code (as in T256 to T277: rebuilt from the committed listings).

The routines run as the listing has them. What belongs to other findings or to the screen layer is replaced by a `ret n`/`retf n` at its entry that Python watches: it records the arguments and answers from a script:
`24BC:034B(cell, 0x70, n)` (the attribute painter, F214), `232A:052F(buffer pointer, block)` (the stored-screen decoder, F213), `26C9:0A12(p, q, n)` and `232A:099B()` (the key reader: the harness writes the next
scripted byte into `DS:DE88`). The caller's frame (the 32 bytes below the frame pointer the nested routines are given), the whole data segment (64 KiB) and the regions the far pointers of the data segment point at are
rewritten before each run and read back after it.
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
    'players': (0x6000, 0x10000, 0x30, 0xD7BE),      # the 15-byte player records (F03: 3921 players; byte +0xD is tested)
    'table': (0x5400, 0x2A00, 0x14, 0xD7D2),       # the game record: byte +4 the manager, the 20-word lists at +0x30 + 0x28 m
    'teams': (0x4C00, 0x4400, 0x100, 0xD7C2),      # 0x3E-byte team records (the squad's 20 words first)
}
DS_SIZE = 0x10000
FP = 0xE000                                        # the frame pointer the nested routines are given (the caller's `bp`): its 32 bytes below are the case's `frame`
FRAME_SIZE = 0x20
STUBS = {           # (segment, offset): (name, the bytes it pops, the words read off the stack, far)
    (0x24BC, 0x034B): ('034B', 8, 4, True), (0x232A, 0x052F): ('052F', 8, 4, True), (0x26C9, 0x0A12): ('0A12', 10, 5, True), (0x232A, 0x099B): ('099B', 0, 0, True),
}
KEY_BYTE = 0xDE88                                  # `099B` leaves the key here: the harness writes the next scripted byte
ENTRIES = {         # name: (segment, offset, far, the arguments in the order pushed: 'F' the frame pointer (the harness's), 'W' a word, 'M' a far pointer (a pair: segment, offset))
    'BB79': (0x0AB9, 0xBB79, False, ['F']), 'BBA8': (0x0AB9, 0xBBA8, False, ['F']), 'C056': (0x0AB9, 0xC056, False, ['M', 'F']),
    '5975': (0x1B55, 0x5975, False, ['M', 'F']), '59C1': (0x1B55, 0x59C1, False, ['F']),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x0AB9, ['seg_0AB9_18.asm']))
        _IMAGE.update(T256.listing_bytes(0x1B55, ['seg_1B55_09.asm']))
        _IMAGE['data'] = T256.data_bytes(0, DS_SIZE)
    return _IMAGE


def initial_data():
    """The initialised data of the data segment (the listing's hex), 64 KiB."""
    return bytearray(image()['data'])


def with_pointers(ds):
    """The data segment with the far pointers of the regions set (the harness writes them before each run: the model's copy carries them too)."""
    ds = bytearray(ds)
    for seg, _, off, at in REGIONS.values():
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
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        return uc

    def _hook(self, uc, address, size, user):
        if address in self.at:
            name, count, skip = self.at[address]
            sp = uc.reg_read(X.UC_X86_REG_SP)
            words = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + skip + 2 * i, 2), 'little') for i in range(count)]      # the lowest address first: the last pushed
            if name == '099B':
                call = (name,)
            elif name == '034B':
                call = (name, (words[3], words[2]), words[1], words[0])
            elif name == '052F':
                call = (name, pointer(words[0:2]), pointer(words[2:4]))
            else:
                call = (name, tuple(reversed(words[3:5])), tuple(reversed(words[1:3])), words[0])
            self.calls.append(call)
            queue = self.script.get(name, [])
            if name == '099B' and queue:
                uc.mem_write(DS_SEG * 16 + KEY_BYTE, bytes([queue.pop(0) & 0xFF]))
            uc.reg_write(X.UC_X86_REG_AX, (0 if name == '099B' else queue.pop(0) if queue else 0) & 0xFFFF)

    def _tramp(self, seg, far, offset):
        """A place in the segment (free of the listing's bytes) for the instruction that calls the routine and the `hlt` after it."""
        for t in range(0x0800, 0xE000, 0x10):
            base = seg * 16 + t
            if base + 8 <= DS_SEG * 16 and not any(base + i in self.image for i in range(8)):
                return t
        raise RuntimeError('no place')

    def run(self, name, args=(), ds=None, regions=None, script=None, frame=None, max_steps=20000):
        """`args` the words in the order pushed (a far pointer as a pair), `ds` the 64 KiB data segment, `regions` {name: bytes} (REGIONS), `script` {stub: [answers]}, `frame` the 32 bytes below `FP`."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.script = [], {k: list(v) for k, v in (script or {}).items()}
        uc.mem_write(DS_SEG * 16, bytes(with_pointers(ds)))
        regions = regions or {}
        for key, (seg, size, _, _) in REGIONS.items():
            uc.mem_write(seg * 16, bytes(regions.get(key, b'')).ljust(size, b'\0'))
        seg, offset, far, spec = ENTRIES[name]
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        uc.mem_write(stack_lo + FP - FRAME_SIZE, bytes(frame or bytes(FRAME_SIZE)).ljust(FRAME_SIZE, b'\0'))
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
                       (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, 0), (X.UC_X86_REG_AX, 0xBEEF), (X.UC_X86_REG_DX, 0xDEAD)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(t, end, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (seg, end - seg * 16):
            return {'error': 'did not return'}
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'calls': list(self.calls),
                'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE)), 'regions': {key: bytes(uc.mem_read(seg_ * 16, size)) for key, (seg_, size, _, _) in REGIONS.items()},
                'frame': bytes(uc.mem_read(stack_lo + FP - FRAME_SIZE, FRAME_SIZE))}


def pointer(words):
    """A far pointer read off the stack (offset, segment) as the name the model uses."""
    off, seg = words
    return ('ds', off) if seg == DS_SEG else ('?', seg, off)
