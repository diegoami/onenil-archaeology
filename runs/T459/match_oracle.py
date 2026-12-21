"""T459: the headless match `0AB9:E8F3` with `0AB9:D904` (does the tie need a winner) and `0AB9:D983` (the chances), run as machine code (T256's method: rebuilt from the committed
listings and the data segment's hex, Unicorn, 16-bit real mode).

For real: E8F3, D904, D983, `1B55:17C2`, `1B55:17F9`, `1B55:19CD`, `1B55:1A1C`, `1998:022B`, `232A:01C5`, `232A:01E3`. Stubbed (a `ret`/`retf n` over the first bytes, each call an event with its words, top of the stack first,
its answer from the state's `values`): `232A:076D` (a random number 1..n), `24BC:0D1C` (the coin: `random(n) = 1`) and `1B55:50EB` (a side's four values; F09). The caller's frame `FRAME` holds the fixture index (`[FRAME-2]`) and the week (`[FRAME+6]`).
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


T256 = _load('t459_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SENT_SEG, SENT_HOLE = 0xF000, 0x9000
NCLUB = 16
LAYOUT = {'clubs': (0xD7C2, 0x5000, 0x0020, 62 * NCLUB), 'calendar': (0xD7CA, 0x6000, 0x0030, 174 * NCLUB), 'scores': (0xD7CE, 0x4000, 0x0010, 58 * NCLUB)}
FRAME = 0x2000
ALL_PARTS = {0x0AB9: 22, 0x1B55: 12, 0x1998: 3, 0x24BC: 4, 0x232A: 2}
STUBS = {       # name: (segment, offset, the return instruction, number of argument words)
    'random': (0x232A, 0x076D, b'\xca\x02\x00', 1),
    'coin': (0x24BC, 0x0D1C, b'\xca\x02\x00', 1),
    'set': (0x1B55, 0x50EB, b'\xca\x06\x00', 3),
}
LIST_AT, D086, D087 = 0xD4FB, 0xD086, 0xD087
WORDS = (0xD674, 0xD676, 0xD678, 0xD67A, 0xD67C, 0xD67E, 0xD680, 0xD682)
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
            seg, off, code, n = STUBS[name]
            uc.mem_write(seg * 16 + off, code)
            self.stubs[seg * 16 + off] = name
        uc.mem_write(SENT_SEG * 16, b'\xf4')
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        self.uc = uc

    def _hook(self, uc, address, size, user):
        name = self.stubs.get(address)
        if name is None:
            return
        n = STUBS[name][3]
        base = SS_SEG * 16 + uc.reg_read(X.UC_X86_REG_SP) + 4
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
            given = state[name]
            buf[:len(given)] = bytes(given)
            uc.mem_write(seg * 16 + off, bytes(buf))
        for addr, raw in state['ds'].items():
            uc.mem_write(ds + addr, bytes(raw))
        base = SS_SEG * 16
        uc.mem_write(base, (state.get('fill', 0) & 0xFFFF).to_bytes(2, 'little') * 0x8000)
        uc.mem_write(base + FRAME - 2, state['index'].to_bytes(2, 'little'))
        uc.mem_write(base + FRAME + 6, state['week'].to_bytes(2, 'little'))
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
        out = {'events': self.events, 'ax': uc.reg_read(X.UC_X86_REG_AX) & 0xFFFF, 'd086': bytes(uc.mem_read(ds + D086, 2)), 'sp': uc.reg_read(X.UC_X86_REG_SP)}
        for name, (ptr, seg, off, size) in LAYOUT.items():
            out[name] = bytes(uc.mem_read(seg * 16 + off, size))
        return out


_CACHE = {}


def runner(*stubs):
    key = tuple(sorted(stubs))
    if key not in _CACHE:
        _CACHE[key] = Runner(key)
    return _CACHE[key]


def e8f3(state, values):
    return runner(*STUBS).run((0x0AB9, 0xE8F3), [FRAME], state, values)


def d904(club, week, state, values):
    return runner(*STUBS).run((0x0AB9, 0xD904), [club, week], state, values)


def d983(k, state, values):
    return runner(*STUBS).run((0x0AB9, 0xD983), [k], state, values)
