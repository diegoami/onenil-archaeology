"""T365: two routines of the match engine's side change, `0AB9:4EAA` (the computer side's pick of the next play for a record) and `53D7` (the pitch's score-side swap: the clamps, the side counter, the notice), run as machine code (as in T256 to T361: rebuilt from the committed listings).

The routines run as the listing has them, with the runtime's `24BC:0402` (a byte clamp). Their callees belong to other findings or to unread routines: they are replaced by a `ret n`/`retf n` at their entry that Python watches: it records the arguments and answers from a script: `0AB9:4E5C()`, `1CD6()`, `32DA(rec)`, `1F99(rec)`, `1ECC(rec)`, `1E28(k, rec)`, `1DB7(b)`, `6D83()`, `1CBB(rec)`, `5083(w, b, w)`, `6DC0()`, `52B6()`, `1998:02DF(DS:DD58)`, `24BC:0D1C(n)` and `0D3F()`. The record argument of `4EAA` is a far pointer to a region of the harness; `53D7` is a nested routine (it is given a static link it does not read). The whole data segment (64 KiB) and the record are rewritten before each run and read back after it. The routines are entered without a trampoline (the return address is `seg:FFFF`).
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


T256 = _load('t365_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REC_SEG, REC_OFF, REC_SIZE = 0x4E00, 0x0010, 0x40      # the record the far pointer argument of `4EAA` names
POINTERS = {}
DS_SIZE = 0x10000
STUBS = {       # (segment, offset): (name, the bytes it pops, the words read off the stack, far)
    (0x0AB9, 0x4E5C): ('4E5C', 0, 0, False), (0x0AB9, 0x1CD6): ('1CD6', 0, 0, False), (0x0AB9, 0x32DA): ('32DA', 4, 2, True), (0x0AB9, 0x1F99): ('1F99', 4, 2, True),
    (0x0AB9, 0x1ECC): ('1ECC', 4, 2, True), (0x24BC, 0x0D1C): ('0D1C', 2, 1, True), (0x24BC, 0x0D3F): ('0D3F', 0, 0, True), (0x0AB9, 0x1E28): ('1E28', 6, 3, True),
    (0x0AB9, 0x1DB7): ('1DB7', 2, 1, False), (0x0AB9, 0x6D83): ('6D83', 0, 0, False), (0x0AB9, 0x1CBB): ('1CBB', 4, 2, True), (0x0AB9, 0x5083): ('5083', 6, 3, False),
    (0x0AB9, 0x6DC0): ('6DC0', 0, 0, False), (0x0AB9, 0x52B6): ('52B6', 0, 0, False), (0x1998, 0x02DF): ('02DF', 4, 2, True),
}
ENTRIES = {     # name: (segment, offset, far, the arguments in the order pushed: 'R' the far pointer to the record, 'L' a static link)
    '4EAA': (0x0AB9, 0x4EAA, True, ['R']), '53D7': (0x0AB9, 0x53D7, False, ['L']),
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
            if name in ('32DA', '1F99', '1ECC', '1CBB', '02DF'):
                call = (name, w[1], w[0])                                  # the far pointer: segment, offset
            elif name == '1E28':
                call = (name, w[2], w[1], w[0])                            # the kind, then the far pointer
            elif name == '5083':
                call = (name, w[2], w[1], w[0])
            elif name in ('0D1C', '1DB7'):
                call = (name, w[0] & 0xFF if name == '1DB7' else w[0])
            else:
                call = (name,)
            self.calls.append(call)
            queue = self.script.get(name, [])
            uc.reg_write(X.UC_X86_REG_AX, (queue.pop(0) if queue else 0) & 0xFFFF)

    def run(self, name, args=(), ds=None, rec=b'', script=None, max_steps=100000):
        """`ds` the 64 KiB data segment, `rows15` the rows `DS:D7BE` points at, `script` {stub: [answers]}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.script = [], {k: list(v) for k, v in (script or {}).items()}
        uc.mem_write(DS_SEG * 16, bytes(with_pointers(ds)))
        uc.mem_write(REC_SEG * 16 + REC_OFF, bytes(rec).ljust(REC_SIZE, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        seg, offset, far, spec = ENTRIES[name]
        sp = 0xFFF0
        words = [REC_SEG, REC_OFF] if ENTRIES[name][3] == ['R'] else [0xF000]                  # the far pointer to the record (segment first), or the static link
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
                'rec': bytes(uc.mem_read(REC_SEG * 16 + REC_OFF, REC_SIZE))}
