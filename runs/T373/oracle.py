"""T373: the match engine's match-phase set-up and substitution-turn loop `0AB9:8434` (the clock byte is raised and clamped, the counters reset, each side's turn is given to a nested routine, the screen is copied, and the turns alternate until the counters decide), run as machine code (as in T256 to T369: rebuilt from the committed listings).

The routine runs as the listing has it, with the runtime's `24BC:0222` (a fill) and `26C9:0A12` (a block move). Its callees belong to other findings or to unread routines: they are replaced by a `ret n`/`retf n` at their entry that Python watches: it records the arguments and answers from a script: `0AB9:1C7E(w)`, `1E14(w)`, `1B55:0E7A(w)`, the nested `7EF0(link)`, `8256(link)` and `8354(link)` (the harness writes the answer of `8354` to the two counters `DS:D0C4` and `D0C5`: the original's routine changes them), `DA41()` and `24BC:0702(cs:8422)`. The whole data segment (64 KiB), the table `DS:D7D2` points at and the two maps are rewritten before each run and read back after it. The routine is entered without a trampoline (the return address is `seg:FFFF`).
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


T256 = _load('t373_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
MAP_A_SEG, MAP_B_SEG, MAP_SIZE = 0x5000, 0x6000, 0x10000   # the maps `DS:D08A` and `D092` point at (offset 0)
TABLE2_SEG, TABLE2_SIZE = 0x4E00, 0x100                # the table `DS:D7D2` points at (its byte +2 is read and written)
POINTERS = {0xD08A: MAP_A_SEG, 0xD092: MAP_B_SEG, 0xD7D2: TABLE2_SEG}      # DS offset: the segment of the far pointer (its offset is 0)
DS_SIZE = 0x10000
COUNTERS = 0xD0C4                                      # the two byte counters `8354` changes
STUBS = {       # (segment, offset): (name, the bytes it pops, the words read off the stack, far)
    (0x0AB9, 0x1C7E): ('1C7E', 2, 1, False), (0x0AB9, 0x1E14): ('1E14', 2, 1, False), (0x1B55, 0x0E7A): ('0E7A', 2, 1, True), (0x0AB9, 0x7EF0): ('7EF0', 2, 1, False),
    (0x0AB9, 0x8256): ('8256', 2, 1, False), (0x0AB9, 0x8354): ('8354', 2, 1, False), (0x0AB9, 0xDA41): ('DA41', 0, 0, False), (0x24BC, 0x0702): ('0702', 4, 2, True),
}
ENTRIES = {     # name: (segment, offset, far, the arguments in the order pushed)
    '8434': (0x0AB9, 0x8434, False, []),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x0AB9, [f'seg_0AB9_{i:02d}.asm' for i in range(1, 23)]))
        _IMAGE.update(T256.listing_bytes(0x24BC, ['seg_24BC_01.asm']))
        _IMAGE.update(T256.listing_bytes(0x26C9, ['seg_26C9_02.asm']))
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
            bp = uc.reg_read(X.UC_X86_REG_BP)
            w = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + skip + 2 * i, 2), 'little') for i in range(count)]      # the lowest address first: the last pushed
            seen = (uc.mem_read(TABLE2_SEG * 16 + 2, 1)[0], uc.mem_read(DS_SEG * 16 + 0xD074, 1)[0])     # the table byte +2 and DS:D074 as the routine has set them
            counters = tuple(uc.mem_read(DS_SEG * 16 + COUNTERS, 2))
            if name in ('7EF0', '8256'):
                call = (name, 'link' if w[0] == bp else w[0])               # the static link: the parent's frame pointer
            elif name == '8354':
                call = (name, 'link' if w[0] == bp else w[0], *counters)    # ... and the two counters
            elif name == '0702':
                call = (name, w[1], w[0], *seen)                           # the far pointer (segment, offset)
            elif name in ('1C7E', '1E14', '0E7A'):
                call = (name, w[0], *seen)
            else:
                call = (name,)
            self.calls.append(call)
            queue = self.script.get(name, [])
            answer = queue.pop(0) if queue else 0
            if name == '8354':
                uc.mem_write(DS_SEG * 16 + COUNTERS, (answer & 0xFFFF).to_bytes(2, 'little'))
            uc.reg_write(X.UC_X86_REG_AX, answer & 0xFFFF)

    def run(self, name, args=(), ds=None, map_a=b'', map_b=b'', table2=b'', script=None, max_steps=300000):
        """`ds` the 64 KiB data segment, `rows15` the rows `DS:D7BE` points at, `script` {stub: [answers]}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.script = [], {k: list(v) for k, v in (script or {}).items()}
        uc.mem_write(DS_SEG * 16, bytes(with_pointers(ds)))
        uc.mem_write(MAP_A_SEG * 16, bytes(map_a).ljust(MAP_SIZE, b'\0'))
        uc.mem_write(MAP_B_SEG * 16, bytes(map_b).ljust(MAP_SIZE, b'\0'))
        uc.mem_write(TABLE2_SEG * 16, bytes(table2).ljust(TABLE2_SIZE, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        seg, offset, far, spec = ENTRIES[name]
        sp = 0xFFF0
        words = []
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
                'map_a': bytes(uc.mem_read(MAP_A_SEG * 16, MAP_SIZE)), 'map_b': bytes(uc.mem_read(MAP_B_SEG * 16, MAP_SIZE)), 'table2': bytes(uc.mem_read(TABLE2_SEG * 16, TABLE2_SIZE))}
