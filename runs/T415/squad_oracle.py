"""T415: the squad pass `1998:1897` and its step `1998:154E` of the watched engine, run as machine code (T256's method: rebuilt from the committed listings and the data segment's hex, Unicorn, 16-bit real mode).

What they call is another routine's and stubbed by a `ret`/`retf n` over its first bytes (n the routine's own) and watched by a code hook: each call is an event with its argument words (the top of the stack first)
and its answer comes from the state's `values`; `1B55:5284` writes its queued answer to the player's byte `p8[+4]`. `1B55:0E7A` and `232A:00F8` run for real.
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


T256 = _load('t415_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SENT_SEG, SENT_HOLE = 0xF000, 0x9000        # the trap for a near return: the code segment 1998 + 0xF000 would fall in the data segment
MAXPID = 700
LAYOUT = {'p8': (0xD7BA, 0x5C00, 0x0070, 8 * (MAXPID + 1)), 'p15': (0xD7BE, 0x6800, 0x0080, 15 * (MAXPID + 1)),
          'clubs': (0xD7C2, 0x5000, 0x0020, 176 * 62), 'game': (0xD7D2, 0x4000, 0x0010, 0x40)}
SCENE = (0x7000, 0x0100)               # a scene record's far pointer (segment, offset): 0x30 bytes
ALL_PARTS = {0x0AB9: 22, 0x1B55: 12, 0x24BC: 4, 0x232A: 2, 0x26C9: 3, 0x1998: 3}
STUBS = {       # name: (segment, offset, the return instruction, number of argument words, 'near' when called near[, an effect of the queued answer])
    'random': (0x232A, 0x076D, b'\xca\x02\x00', 1, False),         # 232A:076D(n): AX, a random number below n
    'count': (0x24BC, 0x0259, b'\xca\x04\x00', 2, False),         # 24BC:0259(byte, number): AL
    'drift': (0x1B55, 0x5284, b'\xca\x02\x00', 1, False, 'p8b4'),  # 1B55:5284(player): the queued answer is written to p8[player][4]
    'chance': (0x24BC, 0x0D1C, b'\xca\x02\x00', 1, False),        # 24BC:0D1C(n): AL
    'part': (0x1998, 0x186C, b'\xca\x02\x00', 1, False),         # 1998:186C(player), `push cs; call`
    'form': (0x1998, 0x14A5, b'\xc2\x04\x00', 2, True),          # 1998:14A5(player, flag)
    'adjust': (0x1998, 0x0DAE, b'\xca\x02\x00', 1, False),        # 1998:0DAE(value): AL, `push cs; call`
    'after': (0x1998, 0x12BE, b'\xca\x02\x00', 1, False),         # 1998:12BE(player), `push cs; call`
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
            seg, off, code, n, near = STUBS[name][:5]
            uc.mem_write(seg * 16 + off, code)
            self.stubs[seg * 16 + off] = name
        uc.mem_write(SENT_SEG * 16, b'\xf4')
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        self.uc = uc

    def _hook(self, uc, address, size, user):
        name = self.stubs.get(address)
        if name is None:
            return
        seg, off, code, n, near = STUBS[name][:5]
        base = SS_SEG * 16 + uc.reg_read(X.UC_X86_REG_SP) + (2 if near else 4)
        words = tuple(int.from_bytes(uc.mem_read(base + 2 * k, 2), 'little') for k in range(n))
        self.events.append((name, words))
        queue = self.values.get(name)
        if queue:
            v = queue.pop(0)
            effect = STUBS[name][5] if len(STUBS[name]) > 5 else None
            if effect == 'p8b4':
                p8seg, p8off = LAYOUT['p8'][1], LAYOUT['p8'][2]
                uc.mem_write(p8seg * 16 + p8off + 8 * words[0] + 4, bytes([v & 0xFF]))
            else:
                uc.reg_write(X.UC_X86_REG_AX, v & 0xFFFF)

    def run(self, entry, args, state, values=None, near=False):
        uc = self.uc
        self.events, self.values = [], {k: list(v) for k, v in (values or {}).items()}
        ds = DS_SEG * 16
        uc.mem_write(ds, bytes(data()))                       # the data segment's initial image
        for name, (ptr, seg, off, size) in LAYOUT.items():
            uc.mem_write(ds + ptr, off.to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
            buf = bytearray(size)
            width = {'p8': 8, 'p15': 15, 'clubs': 62, 'game': 1}[name]
            given = state.get(name, {})
            if isinstance(given, (bytes, bytearray)):
                buf[:len(given)] = bytes(given)                        # the game record: one block of bytes
            else:
                for k, rec in given.items():
                    at = width * (k - 1) if name == 'clubs' else width * k
                    buf[at:at + len(rec)] = bytes(rec)
            uc.mem_write(seg * 16 + off, bytes(buf))
        for addr, raw in state.get('ds', {}).items():
            uc.mem_write(ds + addr, bytes(raw))
        uc.mem_write(SCENE[0] * 16 + SCENE[1], bytes(state.get('scene', bytes(0x30))))
        base = SS_SEG * 16
        uc.mem_write(base, bytes(0x10000))
        for addr, raw in state.get('stack', {}).items():
            uc.mem_write(base + addr, bytes(raw))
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
        p8s, p8o, p8n = LAYOUT['p8'][1:]
        p15s, p15o, p15n = LAYOUT['p15'][1:]
        return {'events': self.events, 'ax': uc.reg_read(X.UC_X86_REG_AX) & 0xFFFF, 'p8': bytes(uc.mem_read(p8s * 16 + p8o, p8n)),
                'p15': bytes(uc.mem_read(p15s * 16 + p15o, p15n)), 'ds': bytes(uc.mem_read(ds, 0x10000)), 'stack': bytes(uc.mem_read(base, 0x10000))}


_CACHE = {}


def runner(*stubs):
    key = tuple(sorted(stubs))
    if key not in _CACHE:
        _CACHE[key] = Runner(key)
    return _CACHE[key]


ENTRY = 0xCCEF               # the scene records: `DS:CCEF + 25 index`


def step(pid, flag, state, values):
    """`1998:154E(flag, player)`: near, pushed player then flag (`ret 4`)."""
    return runner(*STUBS).run((0x1998, 0x154E), [pid, flag], state, values, near=True)


def squad_pass(club, x, y, state, values):
    """`1998:1897(club, x, y)`: far, `retf 6`, pushed club, x, y."""
    return runner(*STUBS).run((0x1998, 0x1897), [club, x, y], state, values)
