"""T329: four leaves of the watched engine that no finding reads, `0AB9:ABD9` (a player's notice), `0AB9:DB68` (the pause prompt), `1998:02DF` (two numbers written to a window) and `1998:0B76` (a table sum),
run as machine code (as in T256 to T325: rebuilt from the committed listings).

The routines run as the listing has them. What belongs to the runtime or to other routines is replaced by a `ret n`/`retf n` at its entry that Python watches: it records the arguments and answers from a script:
`232A:0098(msg, flag)`, `232A:0EC4(ptr, 0xE)`, `232A:041B(...)`, `232A:07C9(0x70, buf, long)`, `232A:030C(x, y, ptr)`, `1998:045C(0, 1)` and the near `0AB9:10B9()`. The whole data segment (64 KiB) and the rows
`DS:D7BA` points at are rewritten before each run and read back after it. The routines are entered without a trampoline (the return address is `seg:FFFF`).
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


T256 = _load('t329_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REC_SEG, REC_OFF = 0x4100, 0x0020                      # the far pointer argument of `02DF` names this record (above the data segment, which ends at linear 0x38640)
ROWS_SEG, ROWS_SIZE = 0x4400, 0x800                    # the 8-byte rows `DS:D7BA` points at (offset 0)
DS_SIZE = 0x10000
POINTERS = {0xD7BA: ROWS_SEG}                          # DS offset: the segment of the far pointer (its offset is 0)
STUBS = {       # (segment, offset): (name, the bytes it pops, the words read off the stack, far)
    (0x232A, 0x0098): ('0098', 6, 3, True), (0x232A, 0x0EC4): ('0EC4', 6, 3, True), (0x232A, 0x041B): ('041B', 14, 7, True), (0x232A, 0x07C9): ('07C9', 10, 5, True),
    (0x232A, 0x030C): ('030C', 8, 4, True), (0x1998, 0x045C): ('045C', 4, 2, True), (0x0AB9, 0x10B9): ('10B9', 0, 0, False),
}
ENTRIES = {     # name: (segment, offset, far, the arguments in the order pushed: 'w' a word, 'P' the far pointer to the record)
    'ABD9': (0x0AB9, 0xABD9, False, ['w', 'w']), 'DB68': (0x0AB9, 0xDB68, False, []), '02DF': (0x1998, 0x02DF, True, ['P']), '0B76': (0x1998, 0x0B76, True, []),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x0AB9, [f'seg_0AB9_{i:02d}.asm' for i in range(1, 23)]))
        _IMAGE.update(T256.listing_bytes(0x1998, ['seg_1998_01.asm', 'seg_1998_02.asm', 'seg_1998_03.asm']))
        _IMAGE.update(T256.listing_bytes(0x232A, ['seg_232A_01.asm']))
        _IMAGE['data'] = T256.data_bytes(0, DS_SIZE)
    return _IMAGE


def initial_data():
    """The initialised data of the data segment (the listing's hex), 64 KiB."""
    return bytearray(image()['data'])


def with_pointers(ds):
    """The data segment with the far pointers set (the harness writes them before each run: the model's copy carries them too)."""
    ds = bytearray(ds)
    for offset, seg in POINTERS.items():
        ds[offset:offset + 4] = (0).to_bytes(2, 'little') + seg.to_bytes(2, 'little')
    return ds


def pointer(seg, off, bp):
    """A far pointer as the name the model uses."""
    if (seg, off) == (REC_SEG, REC_OFF):
        return 'rec'
    if seg == ROWS_SEG:
        return ('rows', off)
    if seg == SS_SEG and off == (bp - 0x104) & 0xFFFF:
        return 'local'
    if seg == DS_SEG:
        return ('ds', off)
    if seg == 0x0AB9:
        return ('cs', off)
    return ('?', seg, off)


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
        for (seg, off), (name, pops, count, far) in STUBS.items():
            address = seg * 16 + off
            if far:
                uc.mem_write(address, b'\xca' + pops.to_bytes(2, 'little') if pops else b'\xcb')
            else:
                uc.mem_write(address, b'\xc2' + pops.to_bytes(2, 'little') if pops else b'\xc3')
            self.at[address] = (name, count, 4 if far else 2)
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        return uc

    def _hook(self, uc, address, size, user):
        if address in self.at:
            name, count, skip = self.at[address]
            sp = uc.reg_read(X.UC_X86_REG_SP)
            bp = uc.reg_read(X.UC_X86_REG_BP)
            w = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + skip + 2 * i, 2), 'little') for i in range(count)]      # the lowest address first: the last pushed
            if name == '0098':                                              # flag, cs, offset
                call = (name, pointer(w[1], w[0], bp), w[2] & 0xFF)
            elif name == '0EC4':                                            # ptr, 0xE
                call = (name, pointer(w[2], w[1], bp), w[0], uc.mem_read(DS_SEG * 16 + 0xDE88, 1)[0], uc.mem_read(w[2] * 16 + w[1], 1)[0])      # (and the key byte and the row byte the routine set for the call)
            elif name == '041B':                                            # the seven words in the order pushed
                call = (name, *reversed(w))
            elif name == '07C9':                                            # 0x70, buffer, dx:ax
                call = (name, w[4], pointer(w[3], w[2], bp), w[1], w[0])
            elif name == '030C':                                            # x, y, ptr
                call = (name, w[3], w[2], pointer(w[1], w[0], bp))
            elif name == '045C':
                call = (name, w[1], w[0])
            else:
                call = (name,)
            self.calls.append(call)
            queue = self.script.get(name, [])
            uc.reg_write(X.UC_X86_REG_AX, (queue.pop(0) if queue else 0) & 0xFFFF)

    def run(self, name, args=(), ds=None, rows=b'', rec=b'', script=None, max_steps=20000):
        """`args` the words in the order pushed (the far pointer of `02DF` is implied), `ds` the 64 KiB data segment, `rows` the rows `DS:D7BA` points at, `rec` the 32 bytes at the record, `script` {stub: [answers]}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.script = [], {k: list(v) for k, v in (script or {}).items()}
        uc.mem_write(DS_SEG * 16, bytes(with_pointers(ds)))
        uc.mem_write(ROWS_SEG * 16, bytes(rows).ljust(ROWS_SIZE, b'\0'))
        uc.mem_write(REC_SEG * 16 + REC_OFF, bytes(rec).ljust(0x20, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        seg, offset, far, spec = ENTRIES[name]
        sp = 0xFFF0
        words, given = [], list(args)
        for kind in spec:
            if kind == 'P':
                words += [REC_SEG, REC_OFF]
            else:
                words.append(given.pop(0))
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        end = seg * 16 + 0xFFFF
        if far:
            sp -= 2
            uc.mem_write(stack_lo + sp, seg.to_bytes(2, 'little'))
        sp -= 2
        uc.mem_write(stack_lo + sp, (0xFFFF).to_bytes(2, 'little'))
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, 0), (X.UC_X86_REG_AX, 0xBEEF), (X.UC_X86_REG_DX, 0xDEAD)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(seg * 16 + offset, end, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (seg, 0xFFFF):
            return {'error': 'did not return'}
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'calls': list(self.calls),
                'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE)), 'rows': bytes(uc.mem_read(ROWS_SEG * 16, ROWS_SIZE)), 'rec': bytes(uc.mem_read(REC_SEG * 16 + REC_OFF, 0x20))}
