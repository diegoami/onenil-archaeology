"""T572: the cup round lists of T262 (`14E6` through `15E2`, `1615`) and T263 (`1B31` through `1746`), with the match line (`1B55:167D`), the second-leg line (`1B55:18BB`) and the title (`1B55:12B1`)
run as machine code in place of the stubs of those oracles.

The listings are T262's / T263's (segment 06E8) and T544's (segments 1B55, 232A, 26C9); the data segment is the initial image. Still stubbed (a `retf n` that Python watches): the four text printers
(`232A:030C`, `041B`, `039D`, `0283`: they record colour, string, row and column, and `030C` and `041B` write `DS:DD64` as their code does), the club's colour `1B55:0EA2` (answered by `colour`), the buffer
fill (`232A:0507`), the stored-screen decoder (`232A:052F`), the buffer copy (`26C9:0A12`) and the key reader (`232A:099B`). The entries of `167D`, `18BB` and `12B1` are watched (their words), not stubbed.
`101E`, `345A` and `0F95` (run by T544) are not called by any of these pages."""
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


T262 = _load('t572_t262_oracle', ROOT / 'runs/T262/oracle.py')
T263 = _load('t572_t263_oracle', ROOT / 'runs/T263/oracle.py')
T544 = _load('t572_t544_oracle', ROOT / 'runs/T544/oracle.py')
T257 = T263.T257
DS_SEG, SS_SEG, SENTINEL_SEG = T262.DS_SEG, T262.SS_SEG, T262.SENTINEL_SEG
SCORE_SEG, SCORE_OFF = 0x6000, 0x0040        # DS:D7CE, 176 * 58 bytes
NAME_SEG, NAME_OFF = 0x7000, 0x0050          # DS:D7B2, 176 * 16 bytes
CLUBS = 176
STUBS = {           # (segment, offset): (name, the return instruction)
    (0x232A, 0x0507): ('clear', b'\xca\x0e\x00'), (0x232A, 0x030C): ('232A:030C', b'\xca\x0e\x00'), (0x232A, 0x041B): ('232A:041B', b'\xca\x0e\x00'),
    (0x232A, 0x039D): ('232A:039D', b'\xca\x0c\x00'), (0x232A, 0x0283): ('232A:0283', b'\xca\x0c\x00'), (0x1B55, 0x0EA2): ('colour', b'\xca\x02\x00'),
    (0x26C9, 0x0A12): ('copy', b'\xca\x0a\x00'), (0x232A, 0x052F): ('screen', b'\xca\x08\x00'), (0x232A, 0x099B): ('key', b'\xcb'),
}
WATCHED = {(0x1B55, 0x167D): 'line', (0x1B55, 0x18BB): 'second', (0x1B55, 0x12B1): 'label'}


def colour(club):
    """The stub's answer for the club's colour `0EA2` (any byte; a different one for neighbouring clubs)."""
    return (club * 37 + 11) & 0xFF


def pointers():
    """{data segment offset: (offset, segment)} of the far pointers of the calendar, the scores and the names."""
    return {0xD7CA: (T257.CAL_OFF, T257.CAL_SEG), 0xD7CE: (SCORE_OFF, SCORE_SEG), 0xD7B2: (NAME_OFF, NAME_SEG)}


def initial_data():
    """The initial data segment with the three pointers set."""
    ds = T544.initial_data()
    for at, (off, seg) in pointers().items():
        ds[at:at + 4] = off.to_bytes(2, 'little') + seg.to_bytes(2, 'little')
    return ds


def score_bytes(scores):
    """{(club, week): byte} to the array `[DS:D7CE]`."""
    out = bytearray(CLUBS * 58)
    for (club, week), value in scores.items():
        out[58 * (club - 1) + week - 1] = value
    return bytes(out)


def name_bytes(names):
    """{club: bytes} (at most 15) to the array `[DS:D7B2]` of 16-byte Pascal strings."""
    out = bytearray(CLUBS * 16)
    for club, name in names.items():
        out[16 * (club - 1):16 * (club - 1) + 1 + len(name)] = bytes([len(name)]) + name
    return bytes(out)


class _Real:
    """The overrides shared by the two oracles: the code of 1B55 / 232A / 26C9, the data, the watched entries and the printers."""

    def _build(self):
        image = {}
        image.update(T262.image())
        image.update(T263.image())
        image.update(T544.image())
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, byte in image.items():
            uc.mem_write(a, bytes([byte]))
        uc.mem_write(SENTINEL_SEG * 16, b'\xf4')
        self.at = {}
        for (seg, off), (name, code) in STUBS.items():
            uc.mem_write(seg * 16 + off, code)
            self.at[seg * 16 + off] = name
        for (seg, off), name in WATCHED.items():
            self.at[seg * 16 + off] = name
        for address in self.at:
            uc.hook_add(unicorn.UC_HOOK_CODE, self._hook, begin=address, end=address)
        return uc

    def _word(self, uc, linear):
        return int.from_bytes(uc.mem_read(linear, 2), 'little')

    def _pstr(self, uc, seg, off):
        n = uc.mem_read(seg * 16 + off, 1)[0]
        return bytes(uc.mem_read(seg * 16 + off + 1, n))

    def _hook(self, uc, address, size, user):
        name, ev = self.at[address], self.events
        w = lambda k: self._word(uc, SS_SEG * 16 + uc.reg_read(X.UC_X86_REG_SP) + 4 + 2 * k)        # the k-th word above the far return address
        if name == 'clear':
            ev.append(('clear', w(6), w(5), w(4), w(3), w(2)))
        elif name in ('232A:030C', '232A:041B'):                                     # (colour, string, row, column, buffer)
            value = w(6) & 0xFF
            uc.mem_write(DS_SEG * 16 + 0xDD64, bytes([value, 0]))
            ev.append(('put', name, value, self._pstr(uc, w(5), w(4)), w(3) & 0xFF, w(2) & 0xFF))
        elif name in ('232A:039D', '232A:0283'):                                     # (string, row, column, buffer): painted in DS:DD64
            value = uc.mem_read(DS_SEG * 16 + 0xDD64, 1)[0]
            ev.append(('put', name, value, self._pstr(uc, w(5), w(4)), w(3) & 0xFF, w(2) & 0xFF))
        elif name == 'colour':
            uc.reg_write(X.UC_X86_REG_AX, colour(w(0)))
        elif name == 'line':
            ev.append(('line', w(3), w(2), w(1), w(0)))                              # (club, week, row, column)
        elif name == 'second':
            row = self._word(uc, w(2) * 16 + w(1))                                   # the variable's value on entry, before the routine adds 1
            ev.append(('second', w(5), w(4), w(3), row, w(0)))
        elif name == 'label':
            ev.append(('label', w(1) & 0xFF, w(0) & 0xFF))
        elif name == 'copy':
            ev.append(('copy',))
        elif name == 'screen':
            ev.append(('screen', w(2)))
        elif name == 'key':
            if not self.keys:
                ev.append(('out of keys',))
                uc.emu_stop()
                return
            uc.mem_write(DS_SEG * 16 + T262.KEY, self.keys.pop(0).to_bytes(2, 'little'))

    def load(self, scores, names):
        """Write the initial data segment, the scores and the names; before every run."""
        if self.uc is None:
            self.uc = self._build()
        self.uc.mem_write(DS_SEG * 16, bytes(initial_data()))
        self.uc.mem_write(SCORE_SEG * 16 + SCORE_OFF, score_bytes(scores))
        self.uc.mem_write(NAME_SEG * 16 + NAME_OFF, name_bytes(names))


class First(_Real, T262.Rounds):
    """`15E2` and `1615` (the round list `14E6`)."""


class Second(_Real, T263.Rounds):
    """`1B31` (the boxes `1746`, the tie line `16EF`, the groups `19F3`)."""
