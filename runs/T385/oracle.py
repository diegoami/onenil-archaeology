"""T385: the match engine's shown-match routine `0AB9:E1F2(club, week)` (the set-up and the clean-up of a match the player watches), run as machine code (as in T256 to T377: rebuilt from the committed listings).

The routine runs as the listing has it, with the runtime's `24BC:0222` (a fill) and `26C9:0A12` (a block move). Its other callees belong to other findings or to unread routines: they are replaced by a `ret n`/`retf n` at their entry that Python watches; it records the arguments and the state the routine has set (the two venue bytes, the two clubs, the flags) and answers from a script: the near `0AB9:19CA`, `88DA`, `9CAC(club)`, `9EF3(club)`, `A23C(side)`, `86E9`, `DA41`, `D5D6(1)`, `DB68`, `E008(link)`, `B570`, and the far `1998:00BA`, `045C(flag, 0)`, `0C7A`, `00CD`, `232A:026C`, `1B55:0E7A(club)` (the low byte), `284E` and `4F89(word)` (the low byte).
The whole data segment (64 KiB), the three screen buffers, the calendar (`DS:D7CA`), the clubs' rows (`D7C2`), the 15-byte player records (`D7BE`) and the table (`D7D2`) are rewritten before each run and read back (the buffers and the data segment) after it. The routine is entered without a trampoline (the return address is `seg:FFFF`).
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


T256 = _load('t385_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
MAP_SIZE, MAP_SEGS = 0x1000, [0x5100, 0x5200, 0x5300]      # `DS:D08A`, `D092`, `D096` point at these (offset 0)
FIX_SEG, FIX_SIZE = 0x5400, 0x1000                          # the calendar `DS:D7CA` points at (174 bytes a club, 3 a week)
ROWS_SEG, ROWS_SIZE = 0x5500, 0x4000                        # the clubs' rows `DS:D7C2` points at (62 bytes a club)
PLAYERS_SEG, PLAYERS_SIZE = 0x5900, 0x2000                  # the player records `DS:D7BE` points at (15 bytes each)
TABLE_SEG, TABLE_SIZE = 0x5B00, 0x100                       # the table `DS:D7D2` points at (its byte +0xF2 is read)
POINTERS = {0xD08A: MAP_SEGS[0], 0xD092: MAP_SEGS[1], 0xD096: MAP_SEGS[2], 0xD7CA: FIX_SEG, 0xD7C2: ROWS_SEG, 0xD7BE: PLAYERS_SEG, 0xD7D2: TABLE_SEG}
DS_SIZE = 0x10000
STATE = (0x0D29, 0x0D2A, 0xD6E4, 0xD6E6, 0x0D91, 0xD0B8, 0xD0C4, 0xD0C6, 0x0D18)       # read at each stub call
STUBS = {       # (segment, offset): (name, the bytes it pops, the words read off the stack, far)
    (0x0AB9, 0x19CA): ('19CA', 0, 0, False), (0x0AB9, 0x88DA): ('88DA', 0, 0, False), (0x0AB9, 0x9CAC): ('9CAC', 2, 1, False), (0x0AB9, 0x9EF3): ('9EF3', 2, 1, False),
    (0x0AB9, 0xA23C): ('A23C', 2, 1, False), (0x0AB9, 0x86E9): ('86E9', 0, 0, False), (0x0AB9, 0xDA41): ('DA41', 0, 0, False), (0x0AB9, 0xD5D6): ('D5D6', 2, 1, False),
    (0x0AB9, 0xDB68): ('DB68', 0, 0, False), (0x0AB9, 0xE008): ('E008', 2, 1, False), (0x0AB9, 0xB570): ('B570', 0, 0, False),
    (0x1998, 0x00BA): ('00BA', 0, 0, True), (0x1998, 0x045C): ('045C', 4, 2, True), (0x1998, 0x0C7A): ('0C7A', 0, 0, True), (0x1998, 0x00CD): ('00CD', 0, 0, True),
    (0x232A, 0x026C): ('026C', 8, 4, True), (0x1B55, 0x0E7A): ('0E7A', 2, 1, True), (0x1B55, 0x284E): ('284E', 0, 0, True), (0x1B55, 0x4F89): ('4F89', 2, 1, True),
}
ANSWERING = ('0E7A', '4F89')
ENTRIES = {     # name: (segment, offset, far, the arguments in the order pushed)
    'E1F2': (0x0AB9, 0xE1F2, False, [0, 0]),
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
            if name == 'A23C':
                w[0] &= 0xFF                                  # a byte pushed as a word: its high byte is stale
            if name == 'E008':
                w = ['link' if w[0] == bp else w[0]]          # the static link: the routine's frame pointer
            state = tuple(uc.mem_read(DS_SEG * 16 + a, 1)[0] for a in STATE)
            self.calls.append((name, *w, *state))
            queue = self.script.get(name, [])
            if not queue and name in ANSWERING:
                self.exhausted = True
            answer = queue.pop(0) if queue else 0
            uc.reg_write(X.UC_X86_REG_AX, answer & 0xFFFF)

    def run(self, name, args=(), ds=None, maps=(), fixtures=b'', rows=b'', players=b'', table=b'', script=None, max_steps=400000):
        """`ds` the 64 KiB data segment, `maps` the three screen buffers, `fixtures`, `rows`, `players`, `table` the regions the data segment points at, `script` {stub: [answers]}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.script, self.exhausted = [], {k: list(v) for k, v in (script or {}).items()}, False
        uc.mem_write(DS_SEG * 16, bytes(with_pointers(ds)))
        for seg, m in zip(MAP_SEGS, maps):
            uc.mem_write(seg * 16, bytes(m).ljust(MAP_SIZE, b'\0'))
        uc.mem_write(FIX_SEG * 16, bytes(fixtures).ljust(FIX_SIZE, b'\0'))
        uc.mem_write(ROWS_SEG * 16, bytes(rows).ljust(ROWS_SIZE, b'\0'))
        uc.mem_write(PLAYERS_SEG * 16, bytes(players).ljust(PLAYERS_SIZE, b'\0'))
        uc.mem_write(TABLE_SEG * 16, bytes(table).ljust(TABLE_SIZE, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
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
                'maps': [bytes(uc.mem_read(s * 16, MAP_SIZE)) for s in MAP_SEGS], 'exhausted': self.exhausted}
