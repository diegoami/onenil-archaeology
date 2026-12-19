"""T327: the forced sale `1B55:378A(m)` and its worker `1B55:3714`, run as machine code (as in T256 to T260: rebuilt from the committed listings).

The listing's own bytes are loaded (T256's loader) and Unicorn runs the routine in 16-bit real mode. The screen layer is stubbed by a `retf n` written over each routine's
first bytes and watched by a code hook: the block move `24BC:01C2` (Move: source, destination, count), the stored-screen decode `232A:052F`, the notice drawing `1B55:0EE3`,
the set builder `26C9:0D94` and the key wait `232A:0795`. `3714` is the task's own and runs for real, twice. The state is written into memory from a dict: the players'
8-byte records `[DS:D7BA]`, 15-byte records `[DS:D7BE]`, the club records `[DS:D7C2]` (62 bytes), the game record `[DS:D7D2]`, the screen pointers `DS:DD58`, `DS:DD5C` and the bytes
`DS:DCB9 + m`.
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


T256 = _load('t327_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SENT_SEG = 0xF000
MAXPID = 3100
LAYOUT = {      # name: (pointer address in DS, segment, offset, size)
    'p8': (0xD7BA, 0x5C00, 0x0070, 8 * (MAXPID + 1)),
    'p15': (0xD7BE, 0x6800, 0x0080, 15 * (MAXPID + 1)),
    'clubs': (0xD7C2, 0x5000, 0x0020, 176 * 62),
    'game': (0xD7D2, 0x4000, 0x0010, 0x40 + 0x28 * 3),
}
SCREEN = {'dd58': (0xDD58, 0x7000, 0x0100), 'dd5c': (0xDD5C, 0x7400, 0x0200)}   # the two screen buffers (far pointers in DS)
DCB9 = 0xDCB9
ALL_PARTS = {0x1B55: 12, 0x24BC: 4, 0x232A: 2, 0x26C9: 3, 0x01EF: 7}
STUBS = {       # name: (segment, offset, the return instruction, number of argument words)
    'move': (0x24BC, 0x01C2, b'\xca\x0a\x00', 5),
    'decode': (0x232A, 0x052F, b'\xca\x08\x00', 4),
    'draw': (0x1B55, 0x0EE3, b'\xca\x06\x00', 3),
    'set': (0x26C9, 0x0D94, b'\xca\x02\x00', 3),
    'wait': (0x232A, 0x0795, b'\xca\x04\x00', 2),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        for seg, n in ALL_PARTS.items():
            _IMAGE.update(T256.listing_bytes(seg, [f'seg_{seg:04X}_{i:02d}.asm' for i in range(1, n + 1)]))
    return _IMAGE


class Runner:
    def __init__(self):
        self.runs = []
        for a in sorted(image()):
            if self.runs and self.runs[-1][0] + len(self.runs[-1][1]) == a:
                self.runs[-1][1].append(image()[a])
            else:
                self.runs.append((a, bytearray([image()[a]])))
        self.uc = self._build()

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        uc.mem_write(SENT_SEG * 16, b'\xf4')
        self.at = {}
        for name, (seg, off, code, _) in STUBS.items():
            uc.mem_write(seg * 16 + off, code)
            self.at[seg * 16 + off] = name
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        return uc

    def _hook(self, uc, address, size, user):
        name = self.at.get(address)
        if name is None:
            return
        words = [int.from_bytes(uc.mem_read(SS_SEG * 16 + uc.reg_read(X.UC_X86_REG_SP) + 4 + 2 * k, 2), 'little')
                 for k in range(STUBS[name][3])]
        self.events.append((name, tuple(words)))        # the words above the far return address, the top of the stack first

    def _state(self, state):
        uc, ds = self.uc, DS_SEG * 16
        for name, (ptr, seg, off, size) in LAYOUT.items():
            uc.mem_write(ds + ptr, off.to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
            data = bytearray(size)
            given = state.get(name, {})
            if name == 'p8':
                for pid, rec in given.items():
                    data[8 * pid:8 * pid + len(rec)] = bytes(rec)
            elif name == 'p15':
                for pid, rec in given.items():
                    data[15 * pid:15 * pid + len(rec)] = bytes(rec)
            elif name == 'clubs':
                for club, rec in given.items():
                    data[62 * (club - 1):62 * (club - 1) + len(rec)] = bytes(rec)
            else:
                data[:len(given)] = bytes(given)
            uc.mem_write(seg * 16 + off, bytes(data))
        for _, (ptr, seg, off) in SCREEN.items():
            uc.mem_write(ds + ptr, off.to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
        uc.mem_write(ds + DCB9, bytes(8))
        for m, club in state['dcb9'].items():
            uc.mem_write(ds + DCB9 + m, bytes([club]))

    def run(self, entry, args, state, max_steps=200000):
        """`entry` (segment, offset) called far; `args` the words pushed first to last. Returns the players' 15-byte records, the events and AX."""
        uc = self.uc
        self.events = []
        self._state(state)
        base = SS_SEG * 16
        uc.mem_write(base, bytes(0x10000))
        sp = 0xFFF0
        for w in list(args) + [SENT_SEG, 0]:
            sp -= 2
            uc.mem_write(base + sp, (w & 0xFFFF).to_bytes(2, 'little'))
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, entry[0]), (X.UC_X86_REG_BP, 0)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(entry[0] * 16 + entry[1], SENT_SEG * 16, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e), 'events': self.events}
        seg, off, size = LAYOUT['p15'][1], LAYOUT['p15'][2], LAYOUT['p15'][3]
        return {'p15': bytes(uc.mem_read(seg * 16 + off, size)), 'events': self.events, 'sp': uc.reg_read(X.UC_X86_REG_SP),
                'stack_seg': SS_SEG}


_RUNNER = []


def runner():
    if not _RUNNER:
        _RUNNER.append(Runner())
    return _RUNNER[0]


def forced_sale(m, state):
    """`1B55:378A(m)`, a far routine called with one word."""
    return runner().run((0x1B55, 0x378A), [m], state)


def image_call(raw, entry, args, max_steps=2_000_000):
    """A far routine run on a whole saved game: the 28 blocks of `raw` (tools/data/save.py) are written where the game keeps them (the blocks behind a far pointer one after the other
    from segment 0x4000), then `entry` is called with `args`. Returns (AX, DX, the routine's own events)."""
    sys.path.insert(0, str(ROOT / 'tools' / 'data'))
    import save
    r = runner()
    uc = r.uc
    r.events = []
    ds = DS_SEG * 16
    seg, o = 0x4000, 0
    for dest, size in save.BLOCKS:
        chunk = bytes(raw[o:o + size])
        o += size
        if dest.startswith('['):
            uc.mem_write(seg * 16, chunk)
            uc.mem_write(ds + int(dest.strip('[]').split(':')[1], 16), (0).to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
            seg += (size + 15) // 16 + 1
        else:
            uc.mem_write(ds + int(dest.split(':')[1], 16), chunk)
    assert seg < 0x9000, hex(seg)
    base = SS_SEG * 16
    uc.mem_write(base, bytes(0x10000))
    sp = 0xFFF0
    for w in list(args) + [SENT_SEG, 0]:
        sp -= 2
        uc.mem_write(base + sp, (w & 0xFFFF).to_bytes(2, 'little'))
    for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                   (X.UC_X86_REG_CS, entry[0]), (X.UC_X86_REG_BP, 0)):
        uc.reg_write(reg, v)
    uc.emu_start(entry[0] * 16 + entry[1], SENT_SEG * 16, count=max_steps)
    return uc.reg_read(X.UC_X86_REG_AX) & 0xFFFF, uc.reg_read(X.UC_X86_REG_DX) & 0xFFFF, r.events
