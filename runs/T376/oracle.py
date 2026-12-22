"""T376 (from T372's harness): the runtime's exit routine `26C9:0116` (Halt) and its entry `011A` (with an error address in CX:BX), run as machine code (rebuilt from the committed listings), with the closing of the two text files `26C9:05C6`, the call through a file record's pointer `0602` and the console output `0232`, `021F`, `0218`, `01F0`, `01FE`, `020A` it reaches.

Every `int n` is consumed by the harness, which records the registers at the interrupt (`('int', n, ax, bx, cx, dx, bp, si, di, ds, es)`); the interrupt 21h with AH 0x4C (terminate) ends the run (`halted`). The stubs are the targets of the file records' pointers (`FNA`, `FNB`: `retf 4`, AX from the script) and the exit procedure (`EXITP`: `retf`; it writes the next exit procedure pointer the script gives to `DS:A50C` and `A50E`)."""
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
REGIONS = {         # name: (segment, size, the offset the data segment's far pointer holds, the data segment's offset of that pointer): the overlay list's nodes (the head's segment is data)
    'ov1': (0xD200, 0x40, 0x0, None), 'ov2': (0xD300, 0x40, 0x0, None),
}
DS_SIZE = 0x10000
FP = 0xE000
FRAME_BASE, FRAME_SIZE = FP - 0x20, 0x40
HALT = (0x26C9, 0x0116)
STUBS = {(0x4D01, 0x0000): ('FNA', 4, 2, True), (0x4E02, 0x0100): ('FNB', 4, 2, True), (0x4F03, 0x0010): ('EXITP', 0, 0, True)}      # (segment, offset): (name, the bytes the `retf` pops, the words recorded, far)          # nothing is stubbed: the timer install, the DOS vector calls (the harness answers `int 21h`), the port writes and the fill run as the listing has them
ENTRIES = {         # name: (segment, offset, far, the arguments in the order pushed: 'F' the frame pointer (the harness's), 'W' a word, 'M' a far pointer (a pair: segment, offset))
    'HALT': (0x26C9, 0x0116, True, []), 'ERR': (0x26C9, 0x011A, False, []),
}
INIT = {'BX': 0xB0B0, 'CX': 0xC0C0, 'SI': 0x5151, 'DI': 0xD1D1, 'DX': 0xDEAD, 'BP': 0}      # the registers at an entry (the caller of a register-argument routine sets its own)
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x26C9, ['seg_26C9_01.asm']))
        _IMAGE.update(T256.listing_bytes(0x26B8, ['seg_26B8_01.asm']))
        _IMAGE.update(T256.listing_bytes(0x232A, ['seg_232A_01.asm']))
        _IMAGE.update(T256.listing_bytes(0x24BC, [f'seg_24BC_0{i}.asm' for i in range(1, 5)]))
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
            call = (name, *reversed(words))
            queue = self.script.get(name, [])
            ax = (queue.pop(0) if queue else 0) & 0xFFFF
            self.calls.append(call)
            if name == 'EXITP':
                queue = self.script.setdefault('exitp', [])
                ptr = queue.pop(0) if queue else (0, 0)
                if ptr is not None:
                    uc.mem_write(DS_SEG * 16 + 0xA50C, (ptr[0] & 0xFFFF).to_bytes(2, 'little') + (ptr[1] & 0xFFFF).to_bytes(2, 'little'))
            else:
                uc.reg_write(X.UC_X86_REG_AX, ax)

    def _intr(self, uc, intno, user):
        """Every `int n` is consumed: the registers at the interrupt are recorded and the registers and flags of the script `intout` (one tuple a call) are set."""
        regs = [X.UC_X86_REG_AX, X.UC_X86_REG_BX, X.UC_X86_REG_CX, X.UC_X86_REG_DX, X.UC_X86_REG_BP, X.UC_X86_REG_SI, X.UC_X86_REG_DI, X.UC_X86_REG_DS, X.UC_X86_REG_ES]
        before = tuple(uc.reg_read(r) & 0xFFFF for r in regs)
        self.calls.append(('int', intno) + before)
        if intno == 0x21 and before[0] >> 8 == 0x4C:
            self.halted = True
            uc.emu_stop()
            return
        queue = self.script.setdefault('intout', [])
        out = tuple(queue.pop(0)) if queue else before + (0x0002,)
        for r, v in zip(regs, out[:9]):
            uc.reg_write(r, v & 0xFFFF)
        uc.reg_write(X.UC_X86_REG_EFLAGS, (out[9] & 0x0ED5) | 0x0002)

    def _tramp(self, seg, far, offset):
        """A place in the segment (free of the listing's bytes) for the instruction that calls the routine and the `hlt` after it."""
        for t in range(0x0800, 0xE000, 0x10):
            base = seg * 16 + t
            if base + 8 <= DS_SEG * 16 and not any(base + i in self.image or any(a <= base + i < a + 4 for a in self.at) for i in range(8)):
                return t
        raise RuntimeError('no place')

    def run(self, name, args=(), ds=None, regions=None, script=None, frame=None, ax=0xBEEF, max_steps=2000000, regs=None):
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
        start_regs = {'SS': SS_SEG, 'SP': sp, 'DS': DS_SEG, 'ES': DS_SEG, 'CS': seg, 'AX': ax, **INIT, **(regs or {})}
        for key, v in start_regs.items():
            uc.reg_write(getattr(X, f'UC_X86_REG_{key}'), v)
        uc.reg_write(X.UC_X86_REG_EFLAGS, 0x0002)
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
