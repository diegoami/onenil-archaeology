"""T335: the human's "Sell" action `1B55:66EE(pid)`, run as machine code (T256's method: rebuilt from the committed listings, Unicorn, 16-bit real mode).

The message routine `232A:0098` runs for real (it shows its message through the notice `24BC:0702` only when its flag is set, and returns the flag). The string helpers, the player's name routine, the question and the notice are
stubbed by a `retf n` over their first bytes (n is the routine's own, so the stack ends as it does in the original) and watched by a code hook: each call is an event, and the question's answer comes from the state.
The state: the players' 8-byte records `[DS:D7BA]` and 15-byte records `[DS:D7BE]`.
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


T256 = _load('t335_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SENT_SEG = 0xF000
MAXPID = 700
LAYOUT = {'p8': (0xD7BA, 0x5C00, 0x0070, 8 * (MAXPID + 1)), 'p15': (0xD7BE, 0x6800, 0x0080, 15 * (MAXPID + 1))}
ALL_PARTS = {0x1B55: 12, 0x24BC: 4, 0x232A: 2, 0x26C9: 3}
STUBS = {       # name: (segment, offset, the return instruction): the routine's own `retf n`
    'begin': (0x26C9, 0x0B53, b'\xca\x04\x00'),        # the string start (`'Sell '`)
    'name': (0x1B55, 0x44DC, b'\xca\x02\x00'),         # the player's name
    'join': (0x26C9, 0x0BD2, b'\xca\x04\x00'),         # the string join
    'ask': (0x232A, 0x06E5, b'\xca\x04\x00'),          # the question; AL = the answer
    'notice': (0x24BC, 0x0702, b'\xca\x04\x00'),       # a message with a key wait
}
_IMAGE = {}


def image():
    if not _IMAGE:
        for seg, n in ALL_PARTS.items():
            _IMAGE.update(T256.listing_bytes(seg, [f'seg_{seg:04X}_{i:02d}.asm' for i in range(1, n + 1)]))
    return _IMAGE


class Runner:
    def __init__(self):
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
        uc.mem_write(SENT_SEG * 16, b'\xf4')
        self.at = {}
        for name, (seg, off, code) in STUBS.items():
            uc.mem_write(seg * 16 + off, code)
            self.at[seg * 16 + off] = name
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        self.uc = uc

    def _hook(self, uc, address, size, user):
        name = self.at.get(address)
        if name is None:
            return
        self.events.append((name,))
        if name == 'ask':
            uc.reg_write(X.UC_X86_REG_AX, self.answers.pop(0) & 0xFFFF)

    def run(self, pid, state, answers):
        uc = self.uc
        self.events, self.answers = [], list(answers)
        ds = DS_SEG * 16
        for name, (ptr, seg, off, size) in LAYOUT.items():
            uc.mem_write(ds + ptr, off.to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
            data = bytearray(size)
            width = 8 if name == 'p8' else 15
            for k, rec in state[name].items():
                data[width * k:width * k + len(rec)] = bytes(rec)
            uc.mem_write(seg * 16 + off, bytes(data))
        base = SS_SEG * 16
        uc.mem_write(base, bytes(0x10000))
        sp = 0xFFF0
        for w in (pid, SENT_SEG, 0):
            sp -= 2
            uc.mem_write(base + sp, (w & 0xFFFF).to_bytes(2, 'little'))
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, 0x1B55), (X.UC_X86_REG_BP, 0x1000)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(0x1B55 * 16 + 0x66EE, SENT_SEG * 16, count=200000)
        except unicorn.UcError as e:
            return {'error': str(e), 'events': self.events}
        seg, off, size = LAYOUT['p15'][1:]
        return {'events': self.events, 'p15': bytes(uc.mem_read(seg * 16 + off, size)), 'sp': uc.reg_read(X.UC_X86_REG_SP)}


_RUNNER = []


def sell(pid, state, answers):
    """`1B55:66EE(pid)`: a far call with one word."""
    if not _RUNNER:
        _RUNNER.append(Runner())
    return _RUNNER[0].run(pid, state, answers)
