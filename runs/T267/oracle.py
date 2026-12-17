"""T267: ten routines of the match engine's decision and set-up helpers (`0AB9:1A38`, `1BD6`, `1CEC`, `2DB4`, `3098`, `32DA`, `3399`, `3B21`, `3B5A`, `3D37`), run as machine code (as in T256 to T266: rebuilt from
the committed listings)

The routines run as the listing has them, with their callees `0000`, `19A0`, `1CBB`, `1CD6`, `1ECC`, `1F33`, `1F5E`, `2129` (read by T265) and the runtime's wrapper `232A:076D`. What belongs to other findings
or to the runtime is replaced by a `ret n`/`retf n` at its entry that Python watches: it records the arguments and answers from a script: the runtime's `random(n)` `24BC:0D01` and the draw `24BC:0D1C(n)`,
the player-record helpers `1B55:4E0C(row)` and `1B55:4F89(row)`, the record writer `1998:093F(ptr)`, and the two rating routines `0AB9:1AE2(rec, w)` and `0AB9:1A4C(rec, 4)`.
The whole data segment (64 KiB, the initialised data of the listing plus the case's bytes) is rewritten before each run and read back after it.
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


T256 = _load('t267_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEG = 0x0AB9
TRAMPOLINE = 0xFE00
REC_SEG, REC_OFF = 0x4100, 0x0020                      # the record a far-pointer argument names (the regions lie above the data segment, which ends at linear 0x38640)
OUT_SEG, OUT_OFF = 0x4300, 0x0010                      # the record `2DB4` writes
ROWS_SEG = 0x4400                                      # the 8-byte rows `DS:D7BA` points at (offset 0)
ROWS_SIZE = 0x800
POINTER = 0xD7BA                                       # DS:D7BA, the far pointer to the rows
DS_SIZE = 0x10000
STUBS = {       # (segment, offset): (name, the bytes it pops, the words read off the stack)
    (0x24BC, 0x0D01): ('0D01', 2, 1), (0x24BC, 0x0D1C): ('0D1C', 2, 1), (0x1B55, 0x4E0C): ('4E0C', 2, 1), (0x1B55, 0x4F89): ('4F89', 2, 1),
    (0x1998, 0x093F): ('093F', 4, 2), (0x0AB9, 0x1AE2): ('1AE2', 6, 3), (0x0AB9, 0x1A4C): ('1A4C', 6, 3),
}
ENTRIES = {     # name: (offset, far, the order of the arguments: 'P' the far pointer to the record, 'Q' the far pointer to the output record, 'w' a word, the first pushed first)
    '1A38': (0x1A38, False, []), '1BD6': (0x1BD6, True, ['w', 'P']), '1CEC': (0x1CEC, False, []), '2DB4': (0x2DB4, False, ['Q', 'w']), '3098': (0x3098, False, []),
    '32DA': (0x32DA, True, ['P']), '3399': (0x3399, True, ['w', 'P']), '3B21': (0x3B21, True, ['P']), '3B5A': (0x3B5A, True, ['P']), '3D37': (0x3D37, False, ['w']),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, [f'seg_0AB9_0{i}.asm' for i in range(1, 8)]))
        _IMAGE.update(T256.listing_bytes(0x232A, ['seg_232A_01.asm']))
        _IMAGE['data'] = T256.data_bytes(0, DS_SIZE)
    return _IMAGE


def initial_data():
    """The initialised data of the data segment (the listing's hex), 64 KiB."""
    return bytearray(image()['data'])


def with_rows_pointer(ds):
    """The data segment with the far pointer `DS:D7BA` set to the rows (the harness writes it before each run: the model's copy carries it too)."""
    ds = bytearray(ds)
    ds[POINTER:POINTER + 4] = (0).to_bytes(2, 'little') + ROWS_SEG.to_bytes(2, 'little')
    return ds


def pointer(words):
    """A far pointer read off the stack (offset, segment) as the name the model uses."""
    off, seg = words
    if (seg, off) == (REC_SEG, REC_OFF):
        return 'rec'
    if (seg, off) == (OUT_SEG, OUT_OFF):
        return 'out'
    if seg == DS_SEG:
        return ('ds', off)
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
        for (seg, off), (name, pops, count) in STUBS.items():
            address = seg * 16 + off
            uc.mem_write(address, b'\xca' + pops.to_bytes(2, 'little'))       # retf n
            self.at[address] = (name, count)
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        return uc

    def _hook(self, uc, address, size, user):
        if address in self.at:
            name, count = self.at[address]
            sp = uc.reg_read(X.UC_X86_REG_SP)
            words = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + 4 + 2 * i, 2), 'little') for i in range(count)]      # the lowest address first: the last pushed
            if name in ('1AE2', '1A4C'):
                call = (name, pointer(words[:2]), words[2])
            elif name == '093F':
                call = (name, pointer(words))
            else:
                call = (name, words[0])
            self.calls.append(call)
            queue = self.script.get(name, [])
            uc.reg_write(X.UC_X86_REG_AX, (queue.pop(0) if queue else 0) & 0xFFFF)

    def run(self, name, args=(), rec=b'', out=b'', ds=None, rows=b'', script=None, max_steps=100000):
        """`name` the routine, `args` the words in the order the routine takes them (the far pointers are implied), `rec` the 32 bytes at the record, `out` the 16 bytes at the output record, `ds` the 64 KiB
        data segment, `rows` the rows `DS:D7BA` points at, `script` {stub: [answers]}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.script = [], {k: list(v) for k, v in (script or {}).items()}
        uc.mem_write(DS_SEG * 16, bytes(with_rows_pointer(ds)))
        uc.mem_write(ROWS_SEG * 16, bytes(rows).ljust(ROWS_SIZE, b'\0'))
        uc.mem_write(REC_SEG * 16 + REC_OFF, bytes(rec).ljust(0x20, b'\0'))
        uc.mem_write(OUT_SEG * 16 + OUT_OFF, bytes(out).ljust(0x10, b'\0'))
        offset, far, spec = ENTRIES[name]
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        sp = 0xFFF0
        words, given = [], list(args)
        for kind in spec:
            if kind == 'P':
                words += [REC_SEG, REC_OFF]                    # the segment, then the offset (the offset on top, at `[bp + 6]` of a far routine)
            elif kind == 'Q':
                words += [OUT_SEG, OUT_OFF]
            else:
                words.append(given.pop(0))
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        t = SEG * 16 + TRAMPOLINE
        if far:
            uc.mem_write(t, b'\x9a' + offset.to_bytes(2, 'little') + SEG.to_bytes(2, 'little') + b'\xf4')
            end = t + 5
        else:
            rel = (offset - (TRAMPOLINE + 3)) & 0xFFFF
            uc.mem_write(t, b'\xe8' + rel.to_bytes(2, 'little') + b'\xf4')
            end = t + 3
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, SEG), (X.UC_X86_REG_BP, 0), (X.UC_X86_REG_AX, 0xBEEF), (X.UC_X86_REG_DX, 0xDEAD)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(t, end, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (SEG, end - SEG * 16):
            return {'error': 'did not return'}
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'calls': list(self.calls),
                'rec': bytes(uc.mem_read(REC_SEG * 16 + REC_OFF, 0x20)), 'out': bytes(uc.mem_read(OUT_SEG * 16 + OUT_OFF, 0x10)),
                'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE))}
