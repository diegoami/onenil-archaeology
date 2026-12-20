"""T388 (from T384's harness): the match set-up's screen routine `1998:045C(head, end)`, run as machine code (rebuilt from the committed listing).

Every callee (the text and screen routines of `232A`, `26C9`, `1B55` and the helpers of the segment `1998`) is replaced by a `ret n`/`retf n` at its entry that Python watches: it records the words it reads off the stack (in the order pushed) and answers AX from the script. The routine's own reads (the data segment and the regions its far pointers hold) and its two writes (`DS:DD64`, `DS:DE88`) run as the listing has them."""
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
    'players': (0x6000, 0x2000, 0x20, 0xD7BA), 'plist': (0x5800, 0x400, 0x10, 0xD7AA), 'rec16': (0x5C00, 0x10, 0x30, 0xD7B2), 'clubs': (0x5400, 0x10, 0x40, 0xD7C2), 'game': (0x5000, 0x40, 0x14, 0xD7D2),
}
DS_SIZE = 0x10000
FP = 0xE000
FRAME_BASE, FRAME_SIZE = FP - 0x20, 0x40
HALT = (0x26C9, 0x0116)
BP = 0xFFE8
STUBS = {           # (segment, offset): (name, the bytes it pops, the words it records, far)
    (0x26C9, 0x0A12): ('0A12', 0xA, 5, True), (0x232A, 0x052F): ('052F', 8, 4, True), (0x1998, 0x02DF): ('02DF', 4, 2, True), (0x1998, 0x0338): ('0338', 0, 0, False), (0x1998, 0x039A): ('039A', 0, 0, False),
    (0x1998, 0x0273): ('0273', 4, 2, True), (0x1B55, 0x724A): ('724A', 4, 2, True), (0x26C9, 0x0C6F): ('0C6F', 2, 4, True), (0x232A, 0x041B): ('041B', 0xE, 7, True), (0x1B55, 0x44DC): ('44DC', 2, 3, True),
    (0x232A, 0x039D): ('039D', 0xC, 6, True), (0x232A, 0x07C9): ('07C9', 4, 4, True), (0x232A, 0x030C): ('030C', 0xE, 7, True), (0x1998, 0x03DB): ('03DB', 8, 4, False), (0x26C9, 0x0BD2): ('0BD2', 4, 2, True),
    (0x1B55, 0x5C6E): ('5C6E', 6, 3, True), (0x232A, 0x0283): ('0283', 0xC, 6, True), (0x232A, 0x099B): ('099B', 0, 0, True),
}
ENTRIES = {         # name: (segment, offset, far, the arguments in the order pushed: 'F' the frame pointer (the harness's), 'W' a word, 'M' a far pointer (a pair: segment, offset))
    '045C': (0x1998, 0x045C, True, ['W', 'W']),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x1998, ['seg_1998_01.asm']))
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
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        uc.hook_add(unicorn.UC_HOOK_INTR, self._intr)
        uc.hook_add(unicorn.UC_HOOK_INSN, lambda uc_, port, size, value, user: self.calls.append(('out', port, value & ((1 << 8 * size) - 1))), None, 1, 0, X.UC_X86_INS_OUT)
        return uc

    def _hook(self, uc, address, size, user):
        if address in self.at:
            name, count, skip = self.at[address]
            sp = uc.reg_read(X.UC_X86_REG_SP)
            words = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + skip + 2 * i, 2), 'little') for i in range(count)]      # the lowest address first: the last pushed
            bp = uc.reg_read(X.UC_X86_REG_BP) & 0xFFFF
            call = (name, *['BP' if w == bp else w for w in reversed(words)])
            queue = self.script.get(name, [])
            ax = (queue.pop(0) if queue else 0) & 0xFFFF
            self.calls.append(call)
            uc.reg_write(X.UC_X86_REG_AX, ax)

    def _intr(self, uc, intno, user):
        """`int 21h`: the get-vector call (AH 0x35) leaves the scripted offset and segment in BX and ES; the set-vector call (AH 0x25) is recorded with DS:DX; the call is consumed (no interrupt table)."""
        ax = uc.reg_read(X.UC_X86_REG_AX)
        ah, al = ax >> 8, ax & 0xFF
        queue = self.script.setdefault('int21:35', [])
        if intno == 0x21 and ah == 0x35:
            offset = (queue.pop(0) if queue else 0) & 0xFFFF
            segment = (queue.pop(0) if queue else 0) & 0xFFFF
            uc.reg_write(X.UC_X86_REG_BX, offset)
            uc.reg_write(X.UC_X86_REG_ES, segment)
            self.calls.append(('int21', 0x35, al))
        elif intno == 0x21 and ah == 0x25:
            self.calls.append(('int21', 0x25, al, uc.reg_read(X.UC_X86_REG_DS), uc.reg_read(X.UC_X86_REG_DX)))
        else:
            self.calls.append(('int', intno, ax))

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
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'dx': uc.reg_read(X.UC_X86_REG_DX), 'balanced': self.halted or uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'halted': self.halted, 'calls': list(self.calls),
                'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE)), 'regions': {key: bytes(uc.mem_read(seg_ * 16, size)) for key, (seg_, size, _, _) in REGIONS.items()},
                'frame': bytes(uc.mem_read(stack_lo + FRAME_BASE, FRAME_SIZE))}


def pointer(words):
    """A far pointer read off the stack (offset, segment) as the name the model uses."""
    off, seg = words
    return ('ds', off) if seg == DS_SEG else ('ss',) if seg == SS_SEG else ('?', seg, off)
