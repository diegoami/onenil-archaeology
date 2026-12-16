"""T266: the match engine's entity-record and pitch-map helpers (`1998:081B`, `084B`, `087B`, `0987`, `09A3`, `09E9`, `0B3F`, `0DD5`, `0E25`), run as machine code (as in T256 to T265: rebuilt from the
committed listings)

Only the runtime library's `random(n)` (`24BC:0D01`) is replaced by a `retf 2` at its entry that Python watches: it records n and answers from a script. Every other routine runs as the listing has it:
the helpers, the clamp `1998:0DAE`, the wrapper `232A:076D` and the long multiply `26C9:0A2A` (on both paths of `DS:A52A`), near and far (a `call`/`hlt` trampoline in the routines' segment).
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


T256 = _load('t266_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEG = 0x1998
TRAMPOLINE = 0xFE00
ENTITY_SEG, ENTITY_OFF = 0x4100, 0x0020                # the entity record (the far-pointer argument; the regions lie above the data segment, which ends at linear 0x38640)
MAP_A_SEG, MAP_B_SEG, ROWS_SEG = 0x4400, 0x4800, 0x4200      # the maps `DS:D08A` and `D092` point at (offset 0), the rows `DS:D7BE` points at
MAP_SIZE = 0x2400                                      # the bytes of a map the model compares (the cells from 0x90E, 40 rows of 160 bytes)
ROWS_SIZE = 0x400
TABLE = (0xA338, 0xA33A)                               # the table `1998:09A3` indexes
VARS = {'D074': (0xD074, 1), '0D32': (0x0D32, 2), '0D2E': (0x0D2E, 2), 'A52A': (0xA52A, 1)}
ENTRIES = {     # name: (offset, far, the arguments: 'P' the far pointer to the record, else a word)
    '081B': (0x081B, True, ['w']), '084B': (0x084B, True, ['w']), '087B': (0x087B, True, ['P']), '0987': (0x0987, True, ['P']),
    '09A3': (0x09A3, True, ['w', 'w', 'P']), '09E9': (0x09E9, True, ['P']), '0B3F': (0x0B3F, True, ['P']),
    '0DD5': (0x0DD5, False, ['w', 'w']), '0E25': (0x0E25, False, ['w', 'w', 'w', 'w']),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, ['seg_1998_01.asm', 'seg_1998_02.asm']))
        _IMAGE.update(T256.listing_bytes(0x26C9, ['seg_26C9_02.asm']))
        _IMAGE.update(T256.listing_bytes(0x232A, ['seg_232A_01.asm']))
    return _IMAGE


class Pitch:
    def __init__(self):
        self.runs = []
        for a in sorted(image()):
            if self.runs and self.runs[-1][0] + len(self.runs[-1][1]) == a:
                self.runs[-1][1].append(image()[a])
            else:
                self.runs.append((a, bytearray([image()[a]])))
        self.uc = None

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        uc.mem_write(0x24BC * 16 + 0x0D01, b'\xca\x02\x00')
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        return uc

    def _hook(self, uc, address, size, user):
        if address == 0x24BC * 16 + 0x0D01:
            sp = uc.reg_read(X.UC_X86_REG_SP)
            self.asked.append(int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + 4, 2), 'little'))      # n (a word)
            uc.reg_write(X.UC_X86_REG_AX, self.script.pop(0) if self.script else 0)

    def run(self, name, args=(), record=b'', map_a=b'', map_b=b'', rows=b'', variables=None, draws=(), max_steps=100000):
        """`name` the routine, `args` the words (the far pointer to the record where the routine takes one), `record` the 32 bytes of the entity record, `map_a`, `map_b` the maps, `rows` the 15-byte rows."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.asked, self.script = [], list(draws)
        ds = DS_SEG * 16
        uc.mem_write(ds + TABLE[0], T256.data_bytes(*TABLE))
        for k, v in (variables or {}).items():
            off, n = VARS[k]
            uc.mem_write(ds + off, (v & ((1 << 8 * n) - 1)).to_bytes(n, 'little'))
        for off, seg in ((0xD08A, MAP_A_SEG), (0xD092, MAP_B_SEG), (0xD7BE, ROWS_SEG)):
            uc.mem_write(ds + off, (0).to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
        uc.mem_write(MAP_A_SEG * 16, bytes(map_a).ljust(MAP_SIZE, b'\0'))
        uc.mem_write(MAP_B_SEG * 16, bytes(map_b).ljust(MAP_SIZE, b'\0'))
        uc.mem_write(ROWS_SEG * 16, bytes(rows).ljust(ROWS_SIZE, b'\0'))
        uc.mem_write(ENTITY_SEG * 16 + ENTITY_OFF, bytes(record).ljust(0x20, b'\0'))
        offset, far, spec = ENTRIES[name]
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        sp = 0xFFF0
        words, given = [], list(args)
        for kind in spec:
            if kind == 'P':
                words += [ENTITY_SEG, ENTITY_OFF]               # the segment, then the offset (the offset on top)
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
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'asked': list(self.asked),
                'record': bytes(uc.mem_read(ENTITY_SEG * 16 + ENTITY_OFF, 0x20)),
                'map_a': bytes(uc.mem_read(MAP_A_SEG * 16, MAP_SIZE)), 'map_b': bytes(uc.mem_read(MAP_B_SEG * 16, MAP_SIZE)),
                'rows': bytes(uc.mem_read(ROWS_SEG * 16, ROWS_SIZE))[:len(rows)]}
