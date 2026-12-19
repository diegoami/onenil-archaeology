"""T337: the match engine's text builder `0AB9:03E4` (a Pascal string made of a table entry with its name parts), run as machine code (as in T256 to T333: rebuilt from the committed listings).

The routine runs as the listing has it, with the runtime's string routines `26C9:0B6D` (assign with a limit), `0B53` (assign) and `0BD2` (concatenation). `1B55:44DC(dest, id)` (the name of an entry, read from the name tables) is replaced by a
`retf 2` at its entry that Python watches: it records the destination (`tmp1` or `tmp2`: the routine's two 0x100-byte locals) and the word, and writes the next scripted Pascal string to the destination. The whole data segment
(64 KiB) and the output string are rewritten before each run and read back after it. The routine is entered without a trampoline (the return address is `seg:FFFF`); it is a nested routine: it is given a static link.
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


T256 = _load('t337_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
OUT_SEG, OUT_OFF, OUT_SIZE = 0x4300, 0x0010, 0x30     # the string the routine writes (the far pointer argument)
DS_SIZE = 0x10000
STUBS = {       # (segment, offset): (name, the bytes it pops, the words read off the stack, far)
    (0x1B55, 0x44DC): ('44DC', 2, 3, True),
}
ENTRIES = {     # name: (segment, offset, far, the arguments in the order pushed)
    '03E4': (0x0AB9, 0x03E4, False, ['n']),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x0AB9, [f'seg_0AB9_{i:02d}.asm' for i in range(1, 23)]))
        _IMAGE.update(T256.listing_bytes(0x26C9, ['seg_26C9_02.asm']))
        _IMAGE['data'] = T256.data_bytes(0, DS_SIZE)
    return _IMAGE


def initial_data():
    """The initialised data of the data segment (the listing's hex), 64 KiB."""
    return bytearray(image()['data'])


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
            w = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + skip + 2 * i, 2), 'little') for i in range(count)]      # the lowest address first: the last pushed: the word, the offset, the segment
            where = {(bp - 0x128) & 0xFFFF: 'tmp1', (bp - 0x228) & 0xFFFF: 'tmp2'}.get(w[1], ('?', w[2], w[1])) if w[2] == SS_SEG else ('?', w[2], w[1])
            self.calls.append((name, where, w[0]))
            queue = self.script.get(name, [])
            text = bytes(queue.pop(0)) if queue else b'\0'
            uc.mem_write(w[2] * 16 + w[1], text)

    def run(self, name, args=(), ds=None, out=b'', script=None, max_steps=200000):
        """`args` the word `n`, `ds` the 64 KiB data segment, `out` the 0x30 bytes at the output string, `script` {stub: [answers]}: the strings `44DC` writes."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.script = [], {k: list(v) for k, v in (script or {}).items()}
        uc.mem_write(DS_SEG * 16, bytes(ds))
        uc.mem_write(OUT_SEG * 16 + OUT_OFF, bytes(out).ljust(OUT_SIZE, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        seg, offset, far, spec = ENTRIES[name]
        sp = 0xFFF0
        words = [OUT_SEG, OUT_OFF, args[0], 0xF000]               # the output pointer (segment, offset), n, the static link
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        end = seg * 16 + 0xFFFF
        sp -= 2
        uc.mem_write(stack_lo + sp, (0xFFFF).to_bytes(2, 'little'))
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, 0xF000), (X.UC_X86_REG_AX, 0xBEEF), (X.UC_X86_REG_DX, 0xDEAD)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(seg * 16 + offset, end, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (seg, 0xFFFF) or uc.reg_read(X.UC_X86_REG_DS) != DS_SEG:
            return {'error': 'did not return'}
        return {'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + 4, 'calls': list(self.calls), 'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE)), 'out': bytes(uc.mem_read(OUT_SEG * 16 + OUT_OFF, OUT_SIZE))}
