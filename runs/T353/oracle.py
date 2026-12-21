"""T353: the match engine's event-window routine `0AB9:6305` (a record's state set, then the screen redrawn for 22 records and a key wait until the window is closed), run as machine code (as in T256 to T349: rebuilt from the committed listings).

The routine runs as the listing has it. Its callees belong to other findings or to unread routines: they are replaced by a `ret n`/`retf n` at their entry that Python watches: it records the arguments and answers from a script: `0AB9:72BB(rec)`, `79ED()`, `1998:00D6(b)`, `24BC:0C58()`, `232A:099B()`, `0AB9:6E28(rec)` and `1F99(rec)` (a record is a far pointer into the data segment). The whole data segment (64 KiB) and the table `DS:D7D2` points at are rewritten before each run and read back after it. The routine is entered without a trampoline (the return address is `seg:FFFF`).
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


T256 = _load('t353_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
TABLE2_SEG, TABLE2_SIZE = 0x4E00, 0x100               # the table `DS:D7D2` points at (its byte +2 is read)
POINTERS = {0xD7D2: TABLE2_SEG}                        # DS offset: the segment of the far pointer (its offset is 0)
DS_SIZE = 0x10000
STUBS = {       # (segment, offset): (name, the bytes it pops, the words read off the stack, far)
    (0x0AB9, 0x72BB): ('72BB', 4, 2, True), (0x0AB9, 0x79ED): ('79ED', 0, 0, False), (0x1998, 0x00D6): ('00D6', 2, 1, True), (0x24BC, 0x0C58): ('0C58', 0, 0, True),
    (0x232A, 0x099B): ('099B', 0, 0, True), (0x0AB9, 0x6E28): ('6E28', 4, 2, True), (0x0AB9, 0x1F99): ('1F99', 4, 2, True),
}
ENTRIES = {     # name: (segment, offset, far, the arguments in the order pushed)
    '6305': (0x0AB9, 0x6305, False, ['w']),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x0AB9, [f'seg_0AB9_{i:02d}.asm' for i in range(1, 23)]))
        _IMAGE.update(T256.listing_bytes(0x24BC, ['seg_24BC_01.asm']))
        _IMAGE['data'] = T256.data_bytes(0, DS_SIZE)
    return _IMAGE


def initial_data():
    """The initialised data of the data segment (the listing's hex), 64 KiB."""
    return bytearray(image()['data'])


def with_pointers(ds):
    """The data segment with the far pointers `DS:D7BA`, `D7BE`, `D7C2` and `D7D2` set (the harness writes them before each run: the model's copy carries them too)."""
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
            w = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + skip + 2 * i, 2), 'little') for i in range(count)]      # the lowest address first: the last pushed
            if name in ('72BB', '6E28', '1F99'):
                call = (name, w[1], w[0], uc.mem_read(DS_SEG * 16 + ((w[0] + 0x13) & 0xFFFF), 1)[0], uc.mem_read(DS_SEG * 16 + 0xD0B8, 1)[0], uc.mem_read(DS_SEG * 16 + 0xD0BA, 1)[0])      # the far pointer: segment, offset; the record's state byte and the two bytes the routine cleared
            elif name == '00D6':
                call = (name, w[0] & 0xFF)
            else:
                call = (name,)
            self.calls.append(call)
            queue = self.script.get(name, [])
            uc.reg_write(X.UC_X86_REG_AX, (queue.pop(0) if queue else 0) & 0xFFFF)

    def run(self, name, args=(), ds=None, table2=b'', script=None, max_steps=200000):
        """`ds` the 64 KiB data segment, `rows15` the rows `DS:D7BE` points at, `script` {stub: [answers]}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.script = [], {k: list(v) for k, v in (script or {}).items()}
        uc.mem_write(DS_SEG * 16, bytes(with_pointers(ds)))
        uc.mem_write(TABLE2_SEG * 16, bytes(table2).ljust(TABLE2_SIZE, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        seg, offset, far, spec = ENTRIES[name]
        sp = 0xFFF0
        words = [args[0]]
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
                       (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, 0xE000), (X.UC_X86_REG_AX, 0xBEEF), (X.UC_X86_REG_DX, 0xDEAD)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(seg * 16 + offset, end, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (seg, 0xFFFF) or uc.reg_read(X.UC_X86_REG_DS) != DS_SEG:
            return {'error': 'did not return'}
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'calls': list(self.calls), 'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE)),
                'table2': bytes(uc.mem_read(TABLE2_SEG * 16, TABLE2_SIZE))}
