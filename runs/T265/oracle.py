"""T265: the match engine's small geometry and side predicates (`0AB9:1C7E`, `1CBB`, `1CD6`, `1E4E`, `1E71`, `1ECC`, `1F0C`, `1F33`, `1F5E`, `1F99`, `1FB6`, `1FD3`, `2029`, `207F`, `20C5`, `20F5`,
`2129`, `215D`, `2304`), run as machine code (as in T256 to T264: rebuilt from the committed listings)

Only the library's draw `24BC:0D1C` (`random(size) = 1`, F187) is replaced by a `retf 2` at its entry that Python watches: it records the size and answers from a script. Every other routine runs as the
listing has it, near and far (a `call`/`hlt` trampoline in the routines' segment).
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


T256 = _load('t265_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEG = 0x0AB9
TRAMPOLINE = 0xFE00                                    # the harness's `call; hlt` in the routines' segment
SCENE_SEG, SCENE_OFF = 0x3100, 0x0020                  # where the scene record (the far-pointer argument) lies
TABLE_A_SEG, TABLE_B_SEG = 0x3200, 0x3300              # the tables `DS:D7BA` (8-byte rows) and `DS:D7BE` (15-byte rows) point at
TABLES = [(0xA338, 0xA33A), (0x0D56, 0x0D58), (0x0A12, 0x0A14)]        # the data tables the routines index
GLOBALS = {'D09F': 0xD09F, 'D0AC': 0xD0AC, 'D0AE': 0xD0AE, 'CF46': 0xCF46, 'CF53': 0xCF53, 'D7BA': 0xD7BA, 'D7BE': 0xD7BE}      # (`DS:CF47` is the high byte of the word `CF46`)
CD02 = 0xCD02                                          # DS:CD02 + 25 i (i = 1 ... 22): the byte `1C7E` fills
REGION = 0xCF46 - CD02                                 # the 580 bytes up to `DS:CF46`, where the globals begin
ENTRIES = {     # name: (offset, far, the bytes of arguments it pops)
    '1C7E': (0x1C7E, False, 2), '1CBB': (0x1CBB, True, 4), '1CD6': (0x1CD6, False, 0), '1E4E': (0x1E4E, True, 4), '1E71': (0x1E71, True, 4), '1ECC': (0x1ECC, True, 4),
    '1F0C': (0x1F0C, True, 4), '1F33': (0x1F33, True, 4), '1F5E': (0x1F5E, True, 6), '1F99': (0x1F99, True, 4), '1FB6': (0x1FB6, True, 4), '1FD3': (0x1FD3, True, 6),
    '2029': (0x2029, True, 6), '207F': (0x207F, True, 6), '20C5': (0x20C5, False, 2), '20F5': (0x20F5, True, 6), '2129': (0x2129, True, 6), '215D': (0x215D, True, 4),
    '2304': (0x2304, True, 6),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, ['seg_0AB9_03.asm', 'seg_0AB9_04.asm']))
    return _IMAGE


class Geometry:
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
        uc.mem_write(0x24BC * 16 + 0x0D1C, b'\xca\x02\x00')
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook, begin=0x24BC * 16 + 0x0D1C, end=0x24BC * 16 + 0x0D1C)      # at the stub only: a hook on every instruction is slow
        return uc

    def _hook(self, uc, address, size, user):
        if address == 0x24BC * 16 + 0x0D1C:
            sp = uc.reg_read(X.UC_X86_REG_SP)
            self.draws.append(int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + 4, 2), 'little'))      # the size (pushed from `0x21 - byte`: a word)
            uc.reg_write(X.UC_X86_REG_AX, self.script.pop(0) if self.script else 0)

    def run(self, name, args=(), record=b'', scene_extra=b'', globals_=None, table_a=b'', table_b=b'', draws=(), max_steps=100000):
        """`name` the routine, `args` the words after the far pointer (or all the words for the near ones, first pushed first), `record` the bytes at the far pointer (the scene record)."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.draws, self.script = [], list(draws)
        ds = DS_SEG * 16
        for lo, hi in TABLES:
            uc.mem_write(ds + lo, T256.data_bytes(lo, hi))
        uc.mem_write(ds + CD02, bytes(REGION))         # the region `1C7E` fills starts clear
        for k, v in (globals_ or {}).items():
            n = 2 if k in ('D0AE', 'CF46', 'D7BA', 'D7BE') else 1
            if k in ('D7BA', 'D7BE'):                  # far pointers: the offset then the segment
                uc.mem_write(ds + GLOBALS[k], (0).to_bytes(2, 'little') + (TABLE_A_SEG if k == 'D7BA' else TABLE_B_SEG).to_bytes(2, 'little'))
            else:
                uc.mem_write(ds + GLOBALS[k], (v & ((1 << 8 * n) - 1)).to_bytes(n, 'little'))
        uc.mem_write(TABLE_A_SEG * 16, bytes(table_a).ljust(0x800, b'\0'))
        uc.mem_write(TABLE_B_SEG * 16, bytes(table_b).ljust(0x800, b'\0'))
        uc.mem_write(SCENE_SEG * 16 + SCENE_OFF, bytes(record).ljust(0x20, b'\0'))
        offset, far, _pops = ENTRIES[name]
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        sp = 0xFFF0
        words = list(args) + ([SCENE_SEG, SCENE_OFF] if far and name not in ('1C7E', '20C5') else [])      # pushed first to last: the word arguments, then the segment and the offset of the far pointer (at `[bp + 6]`)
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
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'draws': list(self.draws),
                'record': bytes(uc.mem_read(SCENE_SEG * 16 + SCENE_OFF, 0x20)),
                'cd02': bytes(uc.mem_read(ds + CD02, REGION))}
