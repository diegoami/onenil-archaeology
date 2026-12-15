"""T260: the job application `0006:01D0` and what follows (`1B55:6C6B`, `01EF:38C0`, `368A`, `27E1`), run as machine code (as in T256 to T259: rebuilt from the committed listings).

A `Runner` is built for one configuration: a set of routines replaced by a `ret`/`retf` at their entry that Python watches (it records the
arguments and, where the routine returns a value, sets it). Everything else is the listing's code. The state is written into memory from a dict:
the game record `[DS:D7D2]`, the club records `[DS:D7C2]` (62 bytes), the club names `[DS:D7B2]` (16 bytes), the players `[DS:D7BE]` (15 bytes),
the managers table `[DS:DCC8]` (4 bytes), the human managers' records `[DS:DCC4]` (94 bytes), and the bytes `DS:DCB9 + m` (the club of the manager `m`).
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


T256 = _load('t260_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SENT_SEG, SENT_OFF = 0xF000, 0x0000          # the far return address; a near return goes to SEG:SENT_HOLE of the routine's own segment
SENT_HOLE = 0xF000
LAYOUT = {      # name: (pointer address in DS, segment, offset, size)
    'game': (0xD7D2, 0x4000, 0x0010, 0x40),
    'clubs': (0xD7C2, 0x5000, 0x0020, 176 * 62),
    'names': (0xD7B2, 0x5400, 0x0030, 176 * 16),
    'players': (0xD7BE, 0x5800, 0x0040, 600 * 15),
    'managers': (0xDCC8, 0x6000, 0x0050, 300 * 4),
    'human': (0xDCC4, 0x6200, 0x0060, 3 * 94),
}
DCB9 = 0xDCB9
ALL_PARTS = {0x0006: 3, 0x01EF: 7, 0x1B55: 12, 0x232A: 2, 0x24BC: 4, 0x26C9: 3}
_IMAGE = {}


def image():
    if not _IMAGE:
        for seg, n in ALL_PARTS.items():
            _IMAGE.update(T256.listing_bytes(seg, [f'seg_{seg:04X}_{i:02d}.asm' for i in range(1, n + 1)]))
    return _IMAGE


def stub(name, seg, off, code, kind):
    return (name, seg, off, code, kind)


RETF2, RETF4, RET2, RET4 = b'\xca\x02\x00', b'\xca\x04\x00', b'\xc2\x02\x00', b'\xc2\x04\x00'
STUBS = {       # name: (segment, offset, the return instruction, where the arguments are, in words after the return address: 1 near, 2 far)
    'notice': (0x24BC, 0x0702, RETF4, 2),      # the message with a key wait: a far pointer to a string
    'ask': (0x232A, 0x06E5, RETF4, 2),         # the Y/N question: a far pointer to the string, AL = 1 for yes
    'take': (0x01EF, 0x38C0, RETF4, 2),        # 38C0(m, club): (club on the top, m below)
    'leave': (0x01EF, 0x368A, RETF2, 2),       # 368A(m)
    'setup': (0x01EF, 0x27E1, RETF2, 2),       # 27E1(m)
    'fire': (0x01EF, 0x2DDA, RET4, 1),         # 2DDA(club, word): near; pushes word, club
    'hire': (0x01EF, 0x2E1C, RET4, 1),         # 2E1C(club, word): near
    'fill': (0x01EF, 0x23B9, RET2, 1),         # 23B9(club): near
    'staff68': (0x1B55, 0x68EB, RETF2, 2),     # 68EB(m): far
    'pick': (0x01EF, 0x2E68, RET2, 1),         # 2E68(kind): near, returns AX
    'value': (0x1B55, 0x357B, RETF2, 2),       # 357B(club): far, returns DX:AX
    'tag': (0x1B55, 0x26BD, RETF2, 2),         # 26BD(club): far, returns AL
}


class Runner:
    def __init__(self, stubs):
        self.stubs = list(stubs)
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
        uc.mem_write(SENT_SEG * 16, b'\xf4')
        self.at = {}
        for name in self.stubs:
            seg, off, code, _ = STUBS[name]
            uc.mem_write(seg * 16 + off, code)
            self.at[seg * 16 + off] = name
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        return uc

    def _w(self, uc, k):
        """The k-th word above the return address of the stub being entered (k = 0 is the first argument on the top)."""
        near = STUBS[self.current][3] == 1
        base = 2 if near else 4
        return int.from_bytes(uc.mem_read(SS_SEG * 16 + uc.reg_read(X.UC_X86_REG_SP) + base + 2 * k, 2), 'little')

    def _pstr(self, uc, k):
        off, seg = self._w(uc, k), self._w(uc, k + 1)
        raw = bytes(uc.mem_read(seg * 16 + off, 1))
        return bytes(uc.mem_read(seg * 16 + off + 1, raw[0])).decode('latin-1')

    def _hook(self, uc, address, size, user):
        name = self.at.get(address)
        if name is None:
            return
        self.current = name
        ev = self.events
        if name == 'notice':
            ev.append(('notice', self._pstr(uc, 0)))
        elif name == 'ask':
            ev.append(('ask', self._pstr(uc, 0)))
            uc.reg_write(X.UC_X86_REG_AX, 1 if self.answers.pop(0) else 0)
        elif name == 'take':
            ev.append(('take', self._w(uc, 1), self._w(uc, 0)))        # (m, club)
        elif name == 'leave':
            ev.append(('leave', self._w(uc, 0)))
        elif name == 'setup':
            ev.append(('setup', self._w(uc, 0)))
        elif name in ('fire', 'hire'):
            ev.append((name, self._w(uc, 0), self._w(uc, 1)))          # (club, word)
        elif name == 'fill':
            ev.append(('fill', self._w(uc, 0)))
        elif name == 'staff68':
            ev.append(('staff68', self._w(uc, 0)))
        elif name == 'pick':
            ev.append(('pick', self._w(uc, 0)))
            uc.reg_write(X.UC_X86_REG_AX, self.values['pick'])
        elif name == 'value':
            ev.append(('value', self._w(uc, 0)))
            uc.reg_write(X.UC_X86_REG_AX, self.values['value'] & 0xFFFF)
            uc.reg_write(X.UC_X86_REG_DX, self.values['value'] >> 16)
        elif name == 'tag':
            ev.append(('tag', self._w(uc, 0)))
            uc.reg_write(X.UC_X86_REG_AX, self.values['tag'])

    def _state(self, uc, state):
        ds = DS_SEG * 16
        for name, (ptr, seg, off, size) in LAYOUT.items():
            uc.mem_write(ds + ptr, off.to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
            data = bytearray(size)
            given = state.get(name, {})
            if name == 'game':
                data[:len(given)] = bytes(given)
            elif name == 'clubs':
                for club, rec in given.items():
                    data[62 * (club - 1):62 * (club - 1) + len(rec)] = bytes(rec)
            elif name == 'names':
                for club, text in given.items():
                    raw = text.encode('latin-1')
                    data[16 * (club - 1):16 * (club - 1) + 1 + len(raw)] = bytes([len(raw)]) + raw
            elif name == 'players':
                for pid, rec in given.items():
                    data[15 * pid:15 * pid + len(rec)] = bytes(rec)
            elif name == 'managers':
                for idx, rec in given.items():
                    data[4 * idx:4 * idx + 4] = bytes(rec)
            elif name == 'human':
                for m, rec in given.items():
                    data[94 * (m - 1):94 * m] = bytes(rec)
            uc.mem_write(seg * 16 + off, bytes(data))
        uc.mem_write(ds + DCB9, bytes(8))
        for m, club in state.get('dcb9', {}).items():
            uc.mem_write(ds + DCB9 + m, bytes([club]))

    def _dump(self, uc):
        out = {}
        for name, (ptr, seg, off, size) in LAYOUT.items():
            out[name] = bytes(uc.mem_read(seg * 16 + off, size))
        out['dcb9'] = bytes(uc.mem_read(DS_SEG * 16 + DCB9, 8))
        return out

    def run(self, entry, args, state, answers=(), values=None, near=False, max_steps=400000):
        """`entry` (segment, offset); `args` the words pushed first to last; `near`: a near call (the return address is a word in the segment)."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.events, self.answers = [], list(answers)
        self.values = dict({'pick': 0x1111, 'value': 0x00020003, 'tag': 7}, **(values or {}))
        self._state(uc, state)
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        sp = 0xFFF0
        ret = [SENT_HOLE] if near else [SENT_SEG, 0]
        if near:
            uc.mem_write(entry[0] * 16 + SENT_HOLE, b'\xf4')
        for w in list(args) + ret:
            sp -= 2
            uc.mem_write(stack_lo + sp, (w & 0xFFFF).to_bytes(2, 'little'))
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, entry[0]), (X.UC_X86_REG_BP, 0)):
            uc.reg_write(reg, v)
        until = entry[0] * 16 + SENT_HOLE if near else SENT_SEG * 16
        try:
            uc.emu_start(entry[0] * 16 + entry[1], until, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e), 'events': self.events}
        if uc.reg_read(X.UC_X86_REG_SP) != 0xFFF0 + (0 if True else 0) - 0 and False:
            pass
        out = self._dump(uc)
        out.update({'events': self.events, 'ax': uc.reg_read(X.UC_X86_REG_AX) & 0xFFFF, 'sp': uc.reg_read(X.UC_X86_REG_SP), 'answers_left': len(self.answers)})
        return out


_CACHE = {}


def runner(*stubs):
    key = tuple(sorted(stubs))
    if key not in _CACHE:
        _CACHE[key] = Runner(key)
    return _CACHE[key]


def apply(club, state, answers, accept_stubbed=False):
    """`0006:01D0(club)` with the messages, the question and `38C0` stubbed; `6C6B`, `0E7A`, `04C0` and `0098` run for real."""
    r = runner('notice', 'ask', 'take')
    return r.run((0x0006, 0x01D0), [club], state, answers, near=True)


def accept(applicant_word, club, state):
    """`1B55:6C6B(word, club)`: the club's test of an applicant (real code)."""
    return runner().run((0x1B55, 0x6C6B), [applicant_word, club], state)


def take(m, club, state):
    """`01EF:38C0(m, club)` with its callees stubbed."""
    return runner('leave', 'fire', 'hire', 'fill', 'setup').run((0x01EF, 0x38C0), [m, club], state)


def leave(m, state, values=None):
    """`01EF:368A(m)` with its callees stubbed."""
    return runner('staff68', 'fire', 'pick', 'hire').run((0x01EF, 0x368A), [m], state, values=values)


def setup(m, state, values=None):
    """`01EF:27E1(m)` with `357B` and `26BD` stubbed (`24BC:0222`, the fill, runs for real)."""
    return runner('value', 'tag').run((0x01EF, 0x27E1), [m], state, values=values)
