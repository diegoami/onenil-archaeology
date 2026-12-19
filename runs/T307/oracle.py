"""T307: the match engine's line tile set-up and phase start `0AB9:033E`, `0143`, `770E`, `6935`, run as machine code (as in T256 to T266: rebuilt from
the committed listings)

The routines run as the listing has them, with their callees: `1CD6`, `1ECC` (F260), `1998:084B`, `087B` (F261), `1A38` (F262), the runtime's `26C9:0E1F` (the bit-set test), `24BC:0402` (the byte clamp), `04C0`, `04FA` (the
signed 32-bit maximum and minimum) and `232A:076D`. What belongs to other findings or to the runtime is replaced by a `ret n`/`retf n` at its entry that Python watches: it records the arguments and answers from a script:
`24BC:0D01` (the library's draw), `0AB9:6E28(rec)`, `1998:00D6(w)`, `1998:01E0(w)` and `1998:093F(ptr)` (not read here). `770E` takes a far pointer to the line record `DS:CF3C` (a record of the data segment). The whole data
segment (64 KiB), the table `DS:D7D2` points at and the two maps are rewritten before each run and read back after it.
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
ENTRY_SEG = 0x1998                                     # the nested routines of the post-match update are in segment 1998; the trampoline there lies on DS:1140 (saved and restored)
REC_SEG, REC_OFF = 0x4100, 0x0020                      # the record a far-pointer argument names (the regions lie above the data segment, which ends at linear 0x38640)
OUT_SEG, OUT_OFF = 0x4300, 0x0010                      # the record `2DB4` writes
ROWS_SEG = 0x4400                                      # the 8-byte rows `DS:D7BA` points at (offset 0)
ROWS_SIZE = 0x800
ROWS15_SEG, ROWS15_SIZE = 0x4800, 0x1000               # the 15-byte rows `DS:D7BE` points at
TEAMS_SEG, TEAMS_SIZE = 0x4C00, 0x400                  # the team records `DS:D7C2` points at
MAP_A_SEG, MAP_B_SEG, MAP_SIZE = 0x5000, 0x6000, 0x10000      # the maps `DS:D08A` and `D092` point at (offset 0): the cells from 0x90E, rows of 160 bytes (the whole 64 KiB segment is compared)
FRAME1 = 0xE000                                        # a frame whose word `+4` is `FRAME` (the static link `6F98` follows twice)
SCREEN_SEG, TABLE3_SEG, TABLE3_SIZE = 0x5400, 0x4F00, 0x400                       # the screen buffer `DS:DD5C` points at (not read: the pointer is recorded) and the table `DS:D7CE` points at
TABLE2_SEG, TABLE2_SIZE = 0x4E00, 0x100                  # the table `DS:D7D2` points at (its byte +2 is read)
LINE_AT = 0xCF3C                                       # the line record `770E` is given: a record of the data segment
POINTERS = {0xD7BA: ROWS_SEG, 0xD7BE: ROWS15_SEG, 0xD7C2: TEAMS_SEG, 0xD08A: MAP_A_SEG, 0xD092: MAP_B_SEG, 0xD7D2: TABLE2_SEG, 0xD0C0: TABLE2_SEG, 0xDD5C: SCREEN_SEG, 0xD7CE: TABLE3_SEG}      # DS offset: the segment of the far pointer (its offset is 0)
FRAME, FRAME_LOW, FRAME_HIGH = 0xF000, 8, 12           # the parent's frame: the stack offset `bp` of the parent, the bytes kept below and above it
DS_SIZE = 0x10000
STUBS = {       # (segment, offset): (name, the bytes it pops, the words read off the stack)
    (0x232A, 0x052F): ('052F', 8, 4), (0x232A, 0x07C9): ('07C9', 4, 2), (0x232A, 0x030C): ('030C', 14, 7), (0x232A, 0x039D): ('039D', 12, 6),
    (0x1B55, 0x1542): ('1542', 6, 3), (0x24BC, 0x034B): ('034B', 8, 4), (0x26B8, 0x0094): ('0094', 6, 3),
}
NEAR_STUBS = {      # near routines: (segment, offset): (name, the bytes it pops, the words read off the stack)
}
ENTRIES = {     # name: (offset, far, the order of the arguments: 'P' the far pointer to the record, 'w' a word)
    '0096': (0x0096, False, ['w']), '00AB': (0x00AB, True, []), '0338': (0x0338, False, []), '039A': (0x039A, False, []), '03DB': (0x03DB, False, ['P', 'w', 'w']),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, [f'seg_0AB9_{i:02d}.asm' for i in range(1, 23)]))
        _IMAGE.update(T256.listing_bytes(0x232A, ['seg_232A_01.asm']))
        _IMAGE.update(T256.listing_bytes(0x1998, ['seg_1998_01.asm', 'seg_1998_02.asm']))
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
    if seg == SCREEN_SEG:
        return ('screen', off)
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
        uc.hook_add(unicorn.UC_HOOK_INSN, self._out, None, 1, 0, X.UC_X86_INS_OUT)
        return uc

    def _out(self, uc, port, size, value, user):
        self.calls.append(('out', port, value & 0xFF))

    def _hook(self, uc, address, size, user):
        if address in self.at:
            name, count, skip = self.at[address]
            sp = uc.reg_read(X.UC_X86_REG_SP)
            words = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + skip + 2 * i, 2), 'little') for i in range(count)]      # the lowest address first: the last pushed
            if name == '052F':
                call = (name, words[0], words[2])                  # the destination and the source (offsets in the data segment)
            elif name == '07C9':
                call = (name, words[0], words[1])                  # the long: low word, high word
            elif name == '030C':
                call = (name, words[0], words[2], words[3])        # the string's offset, the two numbers (the rest is the stack's own buffer)
            elif name == '039D':
                call = (name, words[0], words[2], words[3])
            elif name == '1542':
                call = (name, words[0], words[1], words[2] & 0xFF)
            elif name == '034B':
                call = (name, words[0], words[1] & 0xFF, pointer(words[2:4]))
            else:
                call = (name, *words)
            self.calls.append(call)
            queue = self.script.get(name, [])
            uc.reg_write(X.UC_X86_REG_AX, (queue.pop(0) if queue else 0) & 0xFFFF)

    def run(self, name, args=(), rec=b'', frame=bytes(FRAME_LOW + FRAME_HIGH), ds=None, rows=b'', rows15=b'', teams=b'', script=None, map_a=b'', map_b=b'', table2=b'', max_steps=100000):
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
        uc.mem_write(TABLE2_SEG * 16, bytes(table2).ljust(TABLE2_SIZE, b'\0'))
        uc.mem_write(TABLE3_SEG * 16, bytes(rows15).ljust(TABLE3_SIZE, b'\0')[:TABLE3_SIZE])      # (the `rows15` argument is this task's table3)
        uc.mem_write(MAP_A_SEG * 16, bytes(map_a).ljust(MAP_SIZE, b'\0'))
        uc.mem_write(MAP_B_SEG * 16, bytes(map_b).ljust(MAP_SIZE, b'\0'))
        uc.mem_write(REC_SEG * 16 + REC_OFF, bytes(rec).ljust(0x20, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        offset, far, spec = ENTRIES[name]
        given = list(args)
        if name == '0207':                                     # the parent's local [bp - 2]: the scene index (a word)
            frame = bytearray(frame)
            frame[FRAME_LOW - 2:FRAME_LOW] = (given.pop(0) & 0xFFFF).to_bytes(2, 'little')
            frame = bytes(frame)
        if 'W' in spec:                                        # the parent's frame: the words at -4, -2, +6, +8
            frame = bytearray(frame)
            for at, w in ((FRAME_LOW - 4, given.pop(0)), (FRAME_LOW - 2, given.pop(0)), (FRAME_LOW + 6, given.pop(0)), (FRAME_LOW + 8, given.pop(0))):
                frame[at:at + 2] = (w & 0xFFFF).to_bytes(2, 'little')
            frame = bytes(frame)
        if 'L' in spec:                                        # the nested routine's frame: the four words at +4, +6, +8, +0xA
            frame = bytearray(frame)
            for i in range(4):
                frame[FRAME_LOW + 4 + 2 * i:FRAME_LOW + 6 + 2 * i] = (given.pop(0) & 0xFFFF).to_bytes(2, 'little')
            frame = bytes(frame)
        uc.mem_write(stack_lo + FRAME - FRAME_LOW, with_frame_pointer(frame) if 'G' in spec else bytes(frame))
        uc.mem_write(stack_lo + FRAME1, bytes(8))
        uc.mem_write(stack_lo + FRAME1 + 4, FRAME.to_bytes(2, 'little'))
        sp = 0xFFF0
        words = []
        for kind in spec:
            if kind == 'P':
                words += [REC_SEG, REC_OFF]                    # the segment, then the offset (the offset on top, at `[bp + 6]` of a far routine)
            elif kind in ('L', 'W'):
                words.append(FRAME)                            # the static link
            elif kind == 'F':
                words.append(FRAME)                            # the parent's frame pointer (the static link)
            elif kind == 'G':
                words.append(FRAME1)                           # a frame whose `+4` is the parent's
            elif kind == 'D':
                words += [DS_SEG, LINE_AT]                     # the far pointer to the line record in the data segment
            else:
                words.append(given.pop(0))
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        t = ENTRY_SEG * 16 + TRAMPOLINE
        saved = bytes(uc.mem_read(t, 8))
        if far:
            uc.mem_write(t, b'\x9a' + offset.to_bytes(2, 'little') + ENTRY_SEG.to_bytes(2, 'little') + b'\xf4')
            end = t + 5
        else:
            rel = (offset - (TRAMPOLINE + 3)) & 0xFFFF
            uc.mem_write(t, b'\xe8' + rel.to_bytes(2, 'little') + b'\xf4')
            end = t + 3
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, ENTRY_SEG), (X.UC_X86_REG_BP, 0), (X.UC_X86_REG_AX, 0xBEEF), (X.UC_X86_REG_DX, 0xDEAD)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(t, end, count=max_steps)
        except unicorn.UcError as e:
            uc.mem_write(t, saved)
            return {'error': str(e)}
        uc.mem_write(t, saved)
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (ENTRY_SEG, end - ENTRY_SEG * 16):
            return {'error': 'did not return'}
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'calls': list(self.calls),
                'rec': bytes(uc.mem_read(REC_SEG * 16 + REC_OFF, 0x20)),
                'frame': bytes(uc.mem_read(stack_lo + FRAME - FRAME_LOW, FRAME_LOW + FRAME_HIGH)), 'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE)),
                'table3': bytes(uc.mem_read(TABLE3_SEG * 16, TABLE3_SIZE)), 'map_a': bytes(uc.mem_read(MAP_A_SEG * 16, MAP_SIZE)), 'map_b': bytes(uc.mem_read(MAP_B_SEG * 16, MAP_SIZE))}
