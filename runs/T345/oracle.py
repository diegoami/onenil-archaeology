"""T345: four leaves of the match engine's lineup and condition code, `0AB9:6489` (is the side short of players), `6549` (a player's status bits and a side's counter), `67D0` (a player's form changed and stored) and `6A7A` (the notice
 window), run as machine code (as in T256 to T341: rebuilt from the committed listings).

The routines run as the listing has them, with the runtime's `24BC:01C2` (the overlap-safe move), `03D9` (the word clamp), `04FA` (the smaller of two longs) and `232A:00D5`, `00F8` (a bit set and a bit cleared). What belongs to other findings or to the
runtime is replaced by a `ret n`/`retf n` at its entry that Python watches: it records the arguments (as the words pushed) and answers from a script: `1B55:0E7A(w)`, `1B55:4F89(w)`, the near `0AB9:1E9F(rec)` and `1CBB(rec)`, `232A:052F(dst, src)`,
`1B55:0EE3(w, 0x19, 1)`, `24BC:19A6(w)` (it records a digest of the screen window it finds), `24BC:0C58()` and `232A:099B()`. The whole data segment (64 KiB) and the regions the far pointers of the data segment point at are rewritten before
each run and read back after it. The routines are entered without a trampoline (the return address is `seg:FFFF`).
"""
import hashlib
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


T256 = _load('t345_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
ROWS15_SEG, ROWS15_SIZE = 0x4400, 0x4000              # the 15-byte rows `DS:D7BE` points at
TEAMS_SEG, TEAMS_SIZE = 0x4900, 0x4000                # the 0x3E-byte team records `DS:D7C2` points at
REC_SEG, REC_OFF, REC_SIZE = 0x4E00, 0x0010, 0x40     # the record the far pointer argument of `67D0` names
SCR_A_SEG, SCR_B_SEG, SCR_SIZE = 0x5000, 0x5200, 0x1000   # the screens `DS:DD58` and `DD5C` point at
POINTERS = {0xD7BE: ROWS15_SEG, 0xD7C2: TEAMS_SEG, 0xDD58: SCR_A_SEG, 0xDD5C: SCR_B_SEG}      # DS offset: the segment of the far pointer (its offset is 0)
DS_SIZE = 0x10000
WINDOW = 0xF00                                         # the screen window `6A7A` shows: 0xA0 bytes at +0xF00
STUBS = {       # (segment, offset): (name, the bytes it pops, the words read off the stack, far)
    (0x1B55, 0x0E7A): ('0E7A', 2, 1, True), (0x1B55, 0x4F89): ('4F89', 2, 1, True), (0x0AB9, 0x1E9F): ('1E9F', 4, 2, True), (0x0AB9, 0x1CBB): ('1CBB', 4, 2, True),
    (0x232A, 0x052F): ('052F', 8, 4, True), (0x1B55, 0x0EE3): ('0EE3', 6, 3, True), (0x24BC, 0x19A6): ('19A6', 2, 1, True), (0x24BC, 0x0C58): ('0C58', 0, 0, True), (0x232A, 0x099B): ('099B', 0, 0, True),
}
ENTRIES = {     # name: (segment, offset, far, the arguments in the order pushed: 'w' a word, 'R' the far pointer to the record)
    '6489': (0x0AB9, 0x6489, False, ['w']), '6549': (0x0AB9, 0x6549, False, ['w', 'w']), '67D0': (0x0AB9, 0x67D0, True, ['w', 'w', 'R']), '6A7A': (0x0AB9, 0x6A7A, False, ['w', 'w']),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x0AB9, [f'seg_0AB9_{i:02d}.asm' for i in range(1, 23)]))
        _IMAGE.update(T256.listing_bytes(0x24BC, ['seg_24BC_01.asm']))
        _IMAGE.update(T256.listing_bytes(0x232A, ['seg_232A_01.asm']))
        _IMAGE['data'] = T256.data_bytes(0, DS_SIZE)
    return _IMAGE


def initial_data():
    """The initialised data of the data segment (the listing's hex), 64 KiB."""
    return bytearray(image()['data'])


def with_pointers(ds):
    """The data segment with the far pointers `DS:D7BA`, `D7BE`, `D7C2` and `D7D2` set (the harness writes them before each run: the model's copy carries them too)."""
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
            w = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + skip + 2 * i, 2), 'little') for i in range(count)]      # the lowest address first: the last pushed
            call = (name, *reversed(w))                                    # the words in the order pushed
            if name == '19A6':
                window = bytes(uc.mem_read(SCR_A_SEG * 16 + WINDOW, 0xA0))
                call = (name, w[0], hashlib.sha256(window).hexdigest()[:16])
            self.calls.append(call)
            queue = self.script.get(name, [])
            uc.reg_write(X.UC_X86_REG_AX, (queue.pop(0) if queue else 0) & 0xFFFF)

    def run(self, name, args=(), ds=None, rows15=b'', teams=b'', rec=b'', scr_a=b'', scr_b=b'', script=None, max_steps=100000):
        """`args` the words in the order pushed (the far pointer to the record is implied), `ds` the 64 KiB data segment, the regions the far pointers point at, `script` {stub: [answers]}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.script = [], {k: list(v) for k, v in (script or {}).items()}
        uc.mem_write(DS_SEG * 16, bytes(with_pointers(ds)))
        for seg, size, data in ((ROWS15_SEG, ROWS15_SIZE, rows15), (TEAMS_SEG, TEAMS_SIZE, teams), (SCR_A_SEG, SCR_SIZE, scr_a), (SCR_B_SEG, SCR_SIZE, scr_b)):
            uc.mem_write(seg * 16, bytes(data).ljust(size, b'\0'))
        uc.mem_write(REC_SEG * 16 + REC_OFF, bytes(rec).ljust(REC_SIZE, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        seg, offset, far, spec = ENTRIES[name]
        sp = 0xFFF0
        words, given = [], list(args)
        for kind in spec:
            if kind == 'R':
                words += [REC_SEG, REC_OFF]
            else:
                words.append(given.pop(0))
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        end = seg * 16 + 0xFFFF
        if far:
            sp -= 2
            uc.mem_write(stack_lo + sp, seg.to_bytes(2, 'little'))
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
                'rows15': bytes(uc.mem_read(ROWS15_SEG * 16, ROWS15_SIZE)), 'rec': bytes(uc.mem_read(REC_SEG * 16 + REC_OFF, REC_SIZE)), 'scr_a': bytes(uc.mem_read(SCR_A_SEG * 16, SCR_SIZE)),
                'scr_b': bytes(uc.mem_read(SCR_B_SEG * 16, SCR_SIZE))}
