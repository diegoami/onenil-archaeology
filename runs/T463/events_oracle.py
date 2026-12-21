"""T463: the matchday's random events `0AB9:973E` (the victim), `97E6` (an injury roll), `9804` (a card) and `9840` (the five levels' round), and the swap of a starter `0AB9:9A67`, run as machine code
(T256's method: rebuilt from the committed listings and the data segment's hex, Unicorn, 16-bit real mode).

For real: those five, `232A:00D5` (a bit set) and `24BC:0203` (an exchange of bytes between two buffers). Stubbed (a `ret`/`retf n` over the first bytes; each call an event with its words, the top of the stack first; the answer
from the state's `values`): `232A:076D` (a random number), `1B55:0E7A` (is the club the human's), `1998:1B99` (is the club's opponent of the week the human's), `1998:1394` (an injury roll for a player),
`1998:12BE` (the card pass for a player) and, near, `0AB9:99C4` (the best reserve of a group: T448's). The caller's frame `FRAME` holds the level (`[FRAME-2]`), the victim (`[FRAME-6]`), the club (`[FRAME+4]`) and the slot (`[FRAME-2]`).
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


T256 = _load('t463_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SENT_SEG, SENT_HOLE = 0xF000, 0x9000
MAXPID = 200
NCLUB = 16
LAYOUT = {'p8': (0xD7BA, 0x5C00, 0x0070, 8 * (MAXPID + 1)), 'p15': (0xD7BE, 0x6800, 0x0080, 15 * (MAXPID + 1)), 'clubs': (0xD7C2, 0x5000, 0x0020, 62 * NCLUB),
          'calendar': (0xD7CA, 0x6000, 0x0030, 174 * NCLUB), 'game': (0xD7D2, 0x4000, 0x0010, 0x40)}
FRAME = 0x2000
ALL_PARTS = {0x0AB9: 22, 0x1B55: 12, 0x1998: 3, 0x24BC: 4, 0x232A: 2}
STUBS = {       # name: (segment, offset, the return instruction, number of argument words, 'near' when called near)
    'random': (0x232A, 0x076D, b'\xca\x02\x00', 1, False),
    'human': (0x1B55, 0x0E7A, b'\xca\x02\x00', 1, False),
    'opponent': (0x1998, 0x1B99, b'\xca\x04\x00', 2, False),
    'injury': (0x1998, 0x1394, b'\xca\x02\x00', 1, False),
    'card': (0x1998, 0x12BE, b'\xca\x02\x00', 1, False),
    'best': (0x0AB9, 0x99C4, b'\xc2\x04\x00', 2, True),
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

    def run(self, entry, args, state, values):
        uc = self.uc
        self.events, self.values = [], {k: list(v) for k, v in values.items()}
        ds = DS_SEG * 16
        uc.mem_write(ds, bytes(data()))
        for name, (ptr, seg, off, size) in LAYOUT.items():
            uc.mem_write(seg * 16, bytes(0x10000))                      # nothing is left over from an earlier run beyond the arrays
        for name, (ptr, seg, off, size) in LAYOUT.items():
            uc.mem_write(ds + ptr, off.to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
            buf = bytearray(size)
            width = {'p8': 8, 'p15': 15, 'clubs': 62}.get(name)
            given = state.get(name, {})
            if isinstance(given, (bytes, bytearray)):
                buf[:len(given)] = bytes(given)
            else:
                for k, rec in given.items():
                    at = width * (k - 1) if name == 'clubs' else width * k
                    buf[at:at + len(rec)] = bytes(rec)
            uc.mem_write(seg * 16 + off, bytes(buf))
        for addr, raw in state.get('ds', {}).items():
            uc.mem_write(ds + addr, bytes(raw))
        base = SS_SEG * 16
        uc.mem_write(base, (state.get('fill', 0) & 0xFFFF).to_bytes(2, 'little') * 0x8000)
        for addr, raw in state.get('frame', {}).items():
            uc.mem_write(base + addr, bytes(raw))
        sp = 0xFFF0
        uc.mem_write(entry[0] * 16 + SENT_HOLE, b'\xf4')
        for w in list(args) + [SENT_HOLE]:
            sp -= 2
            uc.mem_write(base + sp, (w & 0xFFFF).to_bytes(2, 'little'))
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG), (X.UC_X86_REG_CS, entry[0]), (X.UC_X86_REG_BP, 0x1000)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(entry[0] * 16 + entry[1], entry[0] * 16 + SENT_HOLE, count=300000)
        except unicorn.UcError as e:
            return {'error': str(e), 'events': self.events}
        out = {'events': self.events, 'ax': uc.reg_read(X.UC_X86_REG_AX) & 0xFFFF, 'sp': uc.reg_read(X.UC_X86_REG_SP), 'frame': bytes(uc.mem_read(base + FRAME - 16, 32)),
               'ds': bytes(uc.mem_read(ds, 0x10000))}
        for name, (ptr, seg, off, size) in LAYOUT.items():
            out[name] = bytes(uc.mem_read(seg * 16 + off, size))
        return out


_CACHE = {}


def runner(*stubs):
    key = tuple(sorted(stubs))
    if key not in _CACHE:
        _CACHE[key] = Runner(key)
    return _CACHE[key]


def call(entry, args, state, values):
    return runner(*STUBS).run((0x0AB9, entry), args, state, values)
