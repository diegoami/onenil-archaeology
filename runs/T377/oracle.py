"""T377: the match engine's human selection screen `0AB9:7EF0` (a nested routine of `8434`: the substitution picking of a human side), run as machine code (as in T256 to T373: rebuilt from the committed listings).

The routine runs as the listing has it, with the runtime's string routines (`26C9:0B53`, `0B6D`, `0BD2`, `0BFE`, `0C6F`), the block move `26C9:0A12` and the clamp `24BC:048C` (with `042B`). Its other callees belong to other findings or to unread routines (the screen unit `232A`, the helpers `1B55:4F89`, `0EA2`, `1FF1`, `0AB9:95B3`, the key poll `24BC:0C58`): they are replaced by a `ret n`/`retf n` at their entry that Python watches; it records the arguments and answers from a script.
The menu `232A:0EC4(selection byte, 0xB)` is the stub whose answer the harness writes (the low byte to `DS:DE88`, the key; the high byte to the selection byte): the original's routine changes both. The routine is nested: its static link is the frame of the parent `8434`, which the harness builds in the stack segment (the side byte at link - 0x1F and the two 12-byte strings at link + 12 side - 0x1A). The whole data segment (64 KiB), the four screen buffers, the rows table and the parent's frame are rewritten before each run and read back after it. The routine is entered without a trampoline (the return address is `seg:FFFF`).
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


T256 = _load('t377_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
MAP_SIZE, MAP_SEGS = 0x1000, [0x5000, 0x5100, 0x5200, 0x5300]      # `DS:D08A`, `D096`, `DD5C`, `DD58` point at these (offset 0)
ROWS_SEG, ROWS_SIZE = 0x4F00, 0x1000                               # `DS:D7C2` points at the rows (62 bytes a club)
SPARE_SEG = 0x4D00                                                 # `DS:D7B2` points here: only passed on, never read
POINTERS = {0xD08A: MAP_SEGS[0], 0xD096: MAP_SEGS[1], 0xDD5C: MAP_SEGS[2], 0xDD58: MAP_SEGS[3], 0xD7C2: ROWS_SEG, 0xD7B2: SPARE_SEG}
DS_SIZE = 0x10000
LINK, FRAME_LO, FRAME_SIZE = 0xA000, 0x20, 0x24                    # the parent's frame pointer; the frame bytes from link - 0x20 to link + 4
KEY = 0xDE88
STUBS = {       # (segment, offset): (name, the bytes it pops, the words read off the stack, far)
    (0x1B55, 0x4F89): ('4F89', 2, 1, True), (0x1B55, 0x0EA2): ('0EA2', 2, 1, True), (0x1B55, 0x1FF1): ('1FF1', 6, 3, True), (0x0AB9, 0x95B3): ('95B3', 2, 1, True),
    (0x232A, 0x052F): ('052F', 8, 4, True), (0x232A, 0x041B): ('041B', 0xE, 7, True), (0x232A, 0x0203): ('0203', 6, 3, True), (0x232A, 0x0783): ('0783', 2, 1, True),
    (0x232A, 0x099B): ('099B', 0, 0, True), (0x232A, 0x0EC4): ('0EC4', 6, 3, True), (0x24BC, 0x0C58): ('0C58', 0, 0, True),
}
ENTRIES = {     # name: (segment, offset, far, the arguments in the order pushed)
    '7EF0': (0x0AB9, 0x7EF0, False, [LINK]),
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
    """The data segment with the far pointers set (the harness writes them before each run: the model's copy carries them too)."""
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
            uc.mem_write(address, b'\xca' + pops.to_bytes(2, 'little') if pops else b'\xcb')
            self.at[address] = (name, count, 4)
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        return uc

    def _hook(self, uc, address, size, user):
        if address in self.at:
            name, count, skip = self.at[address]
            sp = uc.reg_read(X.UC_X86_REG_SP)
            w = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + skip + 2 * i, 2), 'little') for i in range(count)]      # the lowest address first: the last pushed
            ds9a2a, key = uc.mem_read(DS_SEG * 16 + 0x9A2A, 1)[0], uc.mem_read(DS_SEG * 16 + KEY, 1)[0]
            if name == '0EC4':
                call = (name, w[0], uc.mem_read(SS_SEG * 16 + w[1], 1)[0], ds9a2a, key)       # the count and the selection byte before the menu
            elif name in ('4F89', '0C58'):
                call = (name, *w, ds9a2a, key)
            else:
                call = (name, *w, ds9a2a, key)
            self.calls.append(call)
            queue = self.script.get(name, [])
            if not queue and name in ('4F89', '0EA2', '0EC4', '0C58'):
                self.exhausted = True
            answer = queue.pop(0) if queue else 0
            if name == '0EC4':
                uc.mem_write(DS_SEG * 16 + KEY, bytes([answer & 0xFF]))
                uc.mem_write(SS_SEG * 16 + w[1], bytes([(answer >> 8) & 0xFF]))
            uc.reg_write(X.UC_X86_REG_AX, answer & 0xFFFF)

    def run(self, name, args=(), ds=None, maps=(), rows=b'', frame=b'', script=None, max_steps=400000):
        """`ds` the 64 KiB data segment, `maps` the four screen buffers, `rows` the rows table, `frame` the parent's frame bytes (link - 0x20 .. link + 4), `script` {stub: [answers]}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.script, self.exhausted = [], {k: list(v) for k, v in (script or {}).items()}, False
        uc.mem_write(DS_SEG * 16, bytes(with_pointers(ds)))
        for seg, m in zip(MAP_SEGS, maps):
            uc.mem_write(seg * 16, bytes(m).ljust(MAP_SIZE, b'\0'))
        uc.mem_write(ROWS_SEG * 16, bytes(rows).ljust(ROWS_SIZE, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        uc.mem_write(stack_lo + LINK - FRAME_LO, bytes(frame).ljust(FRAME_SIZE, b'\0'))
        seg, offset, far, spec = ENTRIES[name]
        sp = 0xFFF0
        words = list(args) if args else list(spec)
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        end = seg * 16 + 0xFFFF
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
                'maps': [bytes(uc.mem_read(s * 16, MAP_SIZE)) for s in MAP_SEGS], 'frame': bytes(uc.mem_read(stack_lo + LINK - FRAME_LO, FRAME_SIZE)), 'exhausted': self.exhausted}
