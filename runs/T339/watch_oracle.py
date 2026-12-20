"""T339: three small routines of the watched engine, run as machine code (T256's method: rebuilt from the committed listings and the data segment's hex, Unicorn, 16-bit real mode).

`0AB9:9F6E(id, k)` a table lookup on a player, `0AB9:8599(record, role)` the fill of a scene record from a squad slot and `0AB9:7D86()` the half-time set-up's call sequence. What is another routine's
(the slot and side of a scene record, the screen layer) is stubbed by a `ret`/`retf n` over its first bytes (n the routine's own) and watched by a code hook: each call is an event with its argument words
(the top of the stack first) and its answer comes from the state's `values`. The data segment is the committed hex (`T256.data_bytes`), over which the state writes its bytes.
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


T256 = _load('t339_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SENT_SEG, SENT_HOLE = 0xF000, 0xF000
MAXPID = 700
LAYOUT = {'p8': (0xD7BA, 0x5C00, 0x0070, 8 * (MAXPID + 1)), 'p15': (0xD7BE, 0x6800, 0x0080, 15 * (MAXPID + 1)),
          'clubs': (0xD7C2, 0x5000, 0x0020, 176 * 62)}
SCENE = (0x7000, 0x0100)               # a scene record's far pointer (segment, offset): 0x30 bytes
ALL_PARTS = {0x0AB9: 22, 0x1B55: 12, 0x24BC: 4, 0x232A: 2, 0x26C9: 3}
STUBS = {       # name: (segment, offset, the return instruction, number of argument words, 'near' when called near)
    'slot': (0x0AB9, 0x1E9F, b'\xca\x04\x00', 2, False),      # 1E9F(record): AL = the record's squad slot
    'side': (0x0AB9, 0x1CBB, b'\xca\x04\x00', 2, False),      # 1CBB(record): AL = its side (0 or 1)
    'rating': (0x1B55, 0x4A37, b'\xca\x02\x00', 1, False),    # 4A37(club byte): AX
    'form': (0x1B55, 0x4F05, b'\xca\x02\x00', 1, False),      # 4F05(id): AL
    'sidenow': (0x0AB9, 0x1CD6, b'\xc3', 0, True),            # 1CD6(): AL = the side now in play
    'place': (0x0AB9, 0x577F, b'\xc2\x04\x00', 2, True),      # 577F(side, flag): AX
    'draw': (0x0AB9, 0x0F94, b'\xc2\x08\x00', 4, True),       # 0F94(...): the drawing
    'show': (0x0AB9, 0x7C3F, b'\xc3', 0, True),               # 7C3F(): the display
}
_IMAGE = {}
_DATA = []


def image():
    if not _IMAGE:
        for seg, n in ALL_PARTS.items():
            _IMAGE.update(T256.listing_bytes(seg, [f'seg_{seg:04X}_{i:02d}.asm' for i in range(1, n + 1)]))
    return _IMAGE


def data():
    if not _DATA:
        _DATA.append(T256.data_bytes(0, 0x10000))
    return _DATA[0]


class Runner:
    def __init__(self, stubs):
        runs = []
        for a in sorted(image()):
            if runs and runs[-1][0] + len(runs[-1][1]) == a:
                runs[-1][1].append(image()[a])
            else:
                runs.append((a, bytearray([image()[a]])))
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in runs:
            uc.mem_write(a, bytes(run))
        self.stubs = {}
        for name in stubs:
            seg, off, code, n, near = STUBS[name]
            uc.mem_write(seg * 16 + off, code)
            self.stubs[seg * 16 + off] = name
        uc.mem_write(SENT_SEG * 16, b'\xf4')
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        self.uc = uc

    def _hook(self, uc, address, size, user):
        name = self.stubs.get(address)
        if name is None:
            return
        seg, off, code, n, near = STUBS[name]
        base = SS_SEG * 16 + uc.reg_read(X.UC_X86_REG_SP) + (2 if near else 4)
        words = tuple(int.from_bytes(uc.mem_read(base + 2 * k, 2), 'little') for k in range(n))
        self.events.append((name, words))
        queue = self.values.get(name)
        if queue:
            uc.reg_write(X.UC_X86_REG_AX, queue.pop(0) & 0xFFFF)

    def run(self, entry, args, state, values=None, near=False):
        uc = self.uc
        self.events, self.values = [], {k: list(v) for k, v in (values or {}).items()}
        ds = DS_SEG * 16
        uc.mem_write(ds, bytes(data()))                       # the data segment's initial image
        for name, (ptr, seg, off, size) in LAYOUT.items():
            uc.mem_write(ds + ptr, off.to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
            buf = bytearray(size)
            width = {'p8': 8, 'p15': 15, 'clubs': 62}[name]
            for k, rec in state.get(name, {}).items():
                at = width * (k - 1) if name == 'clubs' else width * k
                buf[at:at + len(rec)] = bytes(rec)
            uc.mem_write(seg * 16 + off, bytes(buf))
        for addr, raw in state.get('ds', {}).items():
            uc.mem_write(ds + addr, bytes(raw))
        uc.mem_write(SCENE[0] * 16 + SCENE[1], bytes(state.get('scene', bytes(0x30))))
        base = SS_SEG * 16
        uc.mem_write(base, bytes(0x10000))
        sp = 0xFFF0
        ret = [SENT_HOLE] if near else [SENT_SEG, 0]
        if near:
            uc.mem_write(entry[0] * 16 + SENT_HOLE, b'\xf4')
        for w in list(args) + ret:
            sp -= 2
            uc.mem_write(base + sp, (w & 0xFFFF).to_bytes(2, 'little'))
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, entry[0]), (X.UC_X86_REG_BP, 0x1000)):
            uc.reg_write(reg, v)
        until = entry[0] * 16 + SENT_HOLE if near else SENT_SEG * 16
        try:
            uc.emu_start(entry[0] * 16 + entry[1], until, count=300000)
        except unicorn.UcError as e:
            return {'error': str(e), 'events': self.events}
        return {'events': self.events, 'ax': uc.reg_read(X.UC_X86_REG_AX) & 0xFFFF, 'dx': uc.reg_read(X.UC_X86_REG_DX) & 0xFFFF,
                'scene': bytes(uc.mem_read(SCENE[0] * 16 + SCENE[1], 0x30)), 'ds': bytes(uc.mem_read(ds, 0x10000))}


_CACHE = {}


def runner(*stubs):
    key = tuple(sorted(stubs))
    if key not in _CACHE:
        _CACHE[key] = Runner(key)
    return _CACHE[key]


def table_lookup(pid, k, state):
    """`0AB9:9F6E(pid, k)`: near, nothing stubbed."""
    return runner().run((0x0AB9, 0x9F6E), [pid, k], state, near=True)


def scene_fill(role, state, values):
    """`0AB9:8599(record, role)`: far, the record at `SCENE`; the slot, the side and two lookups are stubbed."""
    return runner('slot', 'side', 'rating', 'form').run((0x0AB9, 0x8599), [role, SCENE[0], SCENE[1]], state, values)


def half_time(state, values):
    """`0AB9:7D86()`: near; the side now in play, the placement, the drawing and the display are stubbed."""
    return runner('sidenow', 'place', 'draw', 'show').run((0x0AB9, 0x7D86), [], state, values, near=True)
