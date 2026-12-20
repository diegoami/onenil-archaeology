"""T395: the match-message routine `0AB9:0577` of the watched engine, run as machine code (T256's method: rebuilt from the committed listings and the data segment's hex, Unicorn, 16-bit real mode).

What it calls is another routine's and stubbed by a `ret`/`retf n` over its first bytes (n the routine's own) and watched by a code hook: each call is an event with its argument words (the top of the stack first), the
frame pointer and the routine's whole frame (the strings it builds). The answers come from the state's `values`; the two stubs with a `text` effect (`232A:07C9`, `0AB9:03E4`) write the queued string to the result
pointer under their arguments. The Pascal string routines of `26C9` (`0B53`, `0BD2`, `0B6D`, `0B91`, `0C81`) run for real. The state's `ds` bytes are written over the data segment's committed image.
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


T256 = _load('t395_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SENT_SEG, SENT_HOLE = 0xF000, 0xF000
MAXPID = 700
LAYOUT = {'p8': (0xD7BA, 0x5C00, 0x0070, 8 * (MAXPID + 1)), 'p15': (0xD7BE, 0x6800, 0x0080, 15 * (MAXPID + 1)),
          'clubs': (0xD7C2, 0x5000, 0x0020, 176 * 62), 'game': (0xD7D2, 0x4000, 0x0010, 0x40),
          'names': (0xD7B2, 0x4800, 0x0010, 16 * 180), 'table': (0xD7CA, 0x7800, 0x0020, 0xAE * 180 + 0x100)}
FRAME = 0x40A
SCENE = (0x7000, 0x0100)               # a scene record's far pointer (segment, offset): 0x30 bytes
ALL_PARTS = {0x0AB9: 22, 0x1B55: 12, 0x24BC: 4, 0x232A: 2, 0x26C9: 3, 0x1998: 3}
STUBS = {       # name: (segment, offset, the return instruction, number of argument words, 'near' when called near[, an effect of the queued answer])
    'ok126d': (0x24BC, 0x126D, b'\xcb', 0, False),                  # 24BC:126D(): AL
    'ok06e5': (0x232A, 0x06E5, b'\xca\x04\x00', 2, False),        # 232A:06E5(string): AL
    'f0555': (0x232A, 0x0555, b'\xca\x0a\x00', 5, False),         # 232A:0555(DS:DD58, string, 25)
    'ok11e3': (0x232A, 0x11E3, b'\xca\x06\x00', 3, False),        # 232A:11E3(characters, count): AL
    'num': (0x232A, 0x07C9, b'\xca\x04\x00', 2, False, 'text'),   # 232A:07C9(long): the string result goes to the pointer under the arguments
    'f142b': (0x1B55, 0x142B, b'\xca\x04\x00', 2, False),        # 1B55:142B(.., byte, byte)
    'f005a': (0x24BC, 0x005A, b'\xca\x04\x00', 2, False),        # 24BC:005A(string)
    'f0702': (0x24BC, 0x0702, b'\xca\x04\x00', 2, False),        # 24BC:0702(string)
    'line': (0x0AB9, 0x03E4, b'\xc2\x04\x00', 2, True, 'text'),   # 03E4(index, frame): the string result goes to the pointer under the arguments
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
        bp = uc.reg_read(X.UC_X86_REG_BP)
        self.events.append((name, words, bp, bytes(uc.mem_read(SS_SEG * 16 + bp - FRAME, FRAME)),
                            tuple(int.from_bytes(uc.mem_read(DS_SEG * 16 + a, 2), 'little') for a in (0xDF02, 0xDF04))))
        queue = self.values.get(name)
        if queue:
            v = queue.pop(0)
            effect = STUBS[name][5] if len(STUBS[name]) > 5 else None
            if effect == 'text':
                at = uc.reg_read(X.UC_X86_REG_SP) + (2 if near else 4) + 2 * n          # the result pointer pushed under the arguments
                off_, seg_ = (int.from_bytes(uc.mem_read(SS_SEG * 16 + at + 2 * k, 2), 'little') for k in range(2))
                uc.mem_write(seg_ * 16 + off_, bytes([len(v)]) + bytes(v))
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
            width = {'p8': 8, 'p15': 15, 'clubs': 62, 'game': 1, 'names': 1, 'table': 1}[name]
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
                'p15': bytes(uc.mem_read(p15s * 16 + p15o, p15n)), 'ds': bytes(uc.mem_read(ds, 0x10000)), 'stack': bytes(uc.mem_read(base, 0x10000)),
                'clubs': bytes(uc.mem_read(LAYOUT['clubs'][1] * 16 + LAYOUT['clubs'][2], LAYOUT['clubs'][3]))}


_CACHE = {}


def runner(*stubs):
    key = tuple(sorted(stubs))
    if key not in _CACHE:
        _CACHE[key] = Runner(key)
    return _CACHE[key]


ENTRY = 0xCCEF               # the scene records: `DS:CCEF + 25 index`


def message(state, values):
    """`0AB9:0577()`: near, no argument. The runtime's string routines of `26C9` run for real."""
    return runner(*STUBS).run((0x0AB9, 0x0577), [], state, values, near=True)
