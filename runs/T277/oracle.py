"""T277: the match engine's step of a player `0AB9:3977`, `3BCF`, `3D66`, `35F8`, run as machine code (as in T256 to T266: rebuilt from
the committed listings)

The routines run as the listing has them, with their callees: T265's, T267's, T269's, T270's, T271's and T274's routines (`3846`, `340D`, `350C`, `2625`, `2EFE`, `2ED4`, `2EEA`, `2E53`, `2C84`, `24EB` ... with `0000`, `19A0`, `1BD6`, `1CBB`, `1CD6`, `1ECC`, `1F33`, `20F5`, `2129`, `2304`, `2327`, `24EB`, `2505`, `2DB4`, `3B21`), the
runtime's `232A:076D`, `24BC:04C0` (the signed 32-bit maximum), `26C9:0A2A` (the long multiply) and `26C9:0A67` (the long divide), the last two on both CPU paths of the byte `DS:A52A`. What belongs to other findings or to the
runtime is replaced by a `ret n`/`retf n` at its entry that Python watches: it records the arguments and answers from a script: `24BC:0D01` (the library's `random(n)`), `24BC:0D1C(n)` and `24BC:0D3F()` (the draws), `1B55:4F89(row)`,
`0AB9:1AE2`, `1A4C` and `293A` (rec, w), `0AB9:1DB7(w)` (a byte: the high byte of the pushed word is stale), `0AB9:6DC0()`, `0AB9:4B14(ptr)` and `1998:0134(a, b)`. The whole data segment (64 KiB) and the rows `DS:D7BA` points at are rewritten before each run and read back after it.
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
ROWS15_SEG, ROWS15_SIZE = 0x4800, 0x1000               # the 15-byte rows `DS:D7BE` points at
TEAMS_SEG, TEAMS_SIZE = 0x4C00, 0x400                  # the team records `DS:D7C2` points at
POINTERS = {0xD7BA: ROWS_SEG, 0xD7BE: ROWS15_SEG, 0xD7C2: TEAMS_SEG}      # DS offset: the segment of the far pointer (its offset is 0)
FRAME, FRAME_LOW, FRAME_HIGH = 0xF000, 8, 10           # the parent's frame: the stack offset `bp` of the parent, the bytes kept below and above it
DS_SIZE = 0x10000
STUBS = {       # (segment, offset): (name, the bytes it pops, the words read off the stack)
    (0x1B55, 0x4F89): ('4F89', 2, 1), (0x0AB9, 0x1A4C): ('1A4C', 6, 3), (0x0AB9, 0x293A): ('293A', 6, 3), (0x24BC, 0x0D3F): ('0D3F', 0, 0),
    (0x24BC, 0x0D01): ('0D01', 2, 1), (0x24BC, 0x0D1C): ('0D1C', 2, 1), (0x0AB9, 0x1AE2): ('1AE2', 6, 3), (0x1998, 0x0134): ('0134', 4, 2), (0x0AB9, 0x4B14): ('4B14', 4, 2),
}
NEAR_STUBS = {      # near routines: (segment, offset): (name, the bytes it pops, the words read off the stack)
    (0x0AB9, 0x1DB7): ('1DB7', 2, 1), (0x0AB9, 0x6DC0): ('6DC0', 0, 0),
}
ENTRIES = {     # name: (offset, far, the order of the arguments: 'P' the far pointer to the record, 'F' the parent's frame pointer (a word))
    '3977': (0x3977, True, ['P']), '3BCF': (0x3BCF, False, ['F']), '3D66': (0x3D66, False, ['F']), '35F8': (0x35F8, True, ['P']),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, [f'seg_0AB9_0{i}.asm' for i in range(1, 9)]))
        _IMAGE.update(T256.listing_bytes(0x232A, ['seg_232A_01.asm']))
        _IMAGE.update(T256.listing_bytes(0x24BC, ['seg_24BC_01.asm']))
        _IMAGE.update(T256.listing_bytes(0x26C9, ['seg_26C9_02.asm']))
        _IMAGE['data'] = T256.data_bytes(0, DS_SIZE)
    return _IMAGE


def initial_data():
    """The initialised data of the data segment (the listing's hex), 64 KiB."""
    return bytearray(image()['data'])


def with_rows_pointer(ds):
    """The data segment with the far pointers `DS:D7BA`, `D7BE` and `D7C2` set (the harness writes them before each run: the model's copy carries them too)."""
    ds = bytearray(ds)
    for offset, seg in POINTERS.items():
        ds[offset:offset + 4] = (0).to_bytes(2, 'little') + seg.to_bytes(2, 'little')
    return ds


def with_frame_pointer(frame):
    """The parent's frame window (`FRAME_LOW` bytes below `bp`, `FRAME_HIGH` above) with the far pointer to the record at `bp + 6` (the harness writes it; the model's copy carries it too)."""
    frame = bytearray(frame)
    frame[FRAME_LOW + 6:FRAME_LOW + 10] = REC_OFF.to_bytes(2, 'little') + REC_SEG.to_bytes(2, 'little')
    return bytes(frame)


def pointer(words):
    """A far pointer read off the stack (offset, segment) as the name the model uses."""
    off, seg = words
    if (seg, off) == (REC_SEG, REC_OFF):
        return 'rec'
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
            uc.mem_write(address, b'\xca' + pops.to_bytes(2, 'little') if pops else b'\xcb')       # retf n
            self.at[address] = (name, count, 4)
        for (seg, off), (name, pops, count) in NEAR_STUBS.items():
            address = seg * 16 + off
            uc.mem_write(address, b'\xc2' + pops.to_bytes(2, 'little') if pops else b'\xc3')       # ret n
            self.at[address] = (name, count, 2)
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        return uc

    def _hook(self, uc, address, size, user):
        if address in self.at:
            name, count, skip = self.at[address]
            sp = uc.reg_read(X.UC_X86_REG_SP)
            words = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + skip + 2 * i, 2), 'little') for i in range(count)]      # the lowest address first: the last pushed
            if name in ('1A4C', '293A', '1AE2'):
                call = (name, pointer(words[:2]), words[2])
            elif name in ('0D3F', '6DC0'):
                call = (name,)
            elif name == '4B14':
                call = (name, pointer(words))
            elif name == '1DB7':
                call = (name, words[0] & 0xFF)
            elif name == '0134':
                call = (name, words[0], words[1])
            else:
                call = (name, words[0])
            self.calls.append(call)
            queue = self.script.get(name, [])
            uc.reg_write(X.UC_X86_REG_AX, (queue.pop(0) if queue else 0) & 0xFFFF)

    def run(self, name, args=(), rec=b'', frame=bytes(FRAME_LOW + FRAME_HIGH), ds=None, rows=b'', rows15=b'', teams=b'', script=None, max_steps=100000):
        """`name` the routine, `args` the words in the order the routine takes them (the far pointers are implied), `rec` the 32 bytes at the record, `out` the 16 bytes at the output record, `ds` the 64 KiB
        data segment, `rows` the rows `DS:D7BA` points at, `script` {stub: [answers]}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.script = [], {k: list(v) for k, v in (script or {}).items()}
        uc.mem_write(DS_SEG * 16, bytes(with_rows_pointer(ds)))
        uc.mem_write(ROWS_SEG * 16, bytes(rows).ljust(ROWS_SIZE, b'\0'))
        uc.mem_write(ROWS15_SEG * 16, bytes(rows15).ljust(ROWS15_SIZE, b'\0'))
        uc.mem_write(TEAMS_SEG * 16, bytes(teams).ljust(TEAMS_SIZE, b'\0'))
        uc.mem_write(REC_SEG * 16 + REC_OFF, bytes(rec).ljust(0x20, b'\0'))
        offset, far, spec = ENTRIES[name]
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        uc.mem_write(stack_lo + FRAME - FRAME_LOW, with_frame_pointer(frame))
        sp = 0xFFF0
        words, given = [], list(args)
        for kind in spec:
            if kind == 'P':
                words += [REC_SEG, REC_OFF]                    # the segment, then the offset (the offset on top, at `[bp + 6]` of a far routine)
            elif kind == 'F':
                words.append(FRAME)                            # the parent's frame pointer (the static link)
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
                'rec': bytes(uc.mem_read(REC_SEG * 16 + REC_OFF, 0x20)),
                'frame': bytes(uc.mem_read(stack_lo + FRAME - FRAME_LOW, FRAME_LOW + FRAME_HIGH)), 'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE))}
