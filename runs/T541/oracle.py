"""T541: `0AB9:1AE2`, `9F6E`, `1CBB` and `1BD6` run as machine code from the committed listings (Unicorn).

The library draw `232A:076D` is stubbed to answer the value given. The stack is filled with one word, so that the
uninitialised local of `1AE2` (the computer side of a club facing a human, confidence 32) holds what the caller asks.
"""
import importlib.util
import struct
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('t541_t256', ROOT / 'runs/T256/oracle.py')
t256 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(t256)

CS, DS, SS = 0x0AB9, t256.DS_SEG, 0x9000
P8, P15 = 0x5000, 0x6000
REC = 0x9000            # the scene record, at DS:9000
NUMBER_DRAW = 0x232A0 + 0x76D
PARTS = [f'seg_0AB9_{n:02d}.asm' for n in (3, 15)]


_MACHINE = []


class Rating:
    def __init__(self):
        self.code = t256.listing_bytes(CS, PARTS)
        tables = t256.data_bytes(0x957D, 0x957D + 22 * 32)
        flags = t256.data_bytes(0x9FB, 0x9FB + 24)
        self.data = {0x957D: tables, 0x9FB: flags}

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for address, byte in self.code.items():
            uc.mem_write(address, bytes([byte]))
        uc.mem_write(NUMBER_DRAW, b'\xca\x02\x00')          # retf 2; AX is set by the hook
        for at, raw in self.data.items():
            uc.mem_write(DS * 16 + at, bytes(raw))

        def hook(u, address, size, user):
            u.reg_write(X.UC_X86_REG_AX, _MACHINE[0][1][0])

        uc.hook_add(unicorn.UC_HOOK_CODE, hook, begin=NUMBER_DRAW, end=NUMBER_DRAW)
        return uc

    def _machine(self, *, player, record, d1ce, d29, stale, draw):
        if not _MACHINE:                                    # one machine: each holds a large translator buffer
            _MACHINE.append((self._build(), [0]))
        uc, cell = _MACHINE[0]
        cell[0] = draw[1]
        uc.mem_write(SS * 16, struct.pack('<H', stale) * 0x8000)
        ds = DS * 16
        uc.mem_write(ds + 0xD7BA, struct.pack('<HH', 0, P8))
        uc.mem_write(ds + 0xD7BE, struct.pack('<HH', 0, P15))
        uc.mem_write(P8 * 16 + 8 * 1, bytes([1, 25, 0, 0, player['rating'], player['second'],
                                            player['position'], player['position']]))
        row = bytearray(15)
        row[6], row[8] = player['confidence'], player['energy']
        uc.mem_write(P15 * 16 + 15 * 1, bytes(row))
        rec = bytearray(25)
        rec[7], rec[0x12], rec[0x16] = record['index'], record.get('bonus', 0), record.get('halved', 0)
        struct.pack_into('<H', rec, 0xE, 1)
        uc.mem_write(ds + REC, bytes(rec))
        uc.mem_write(ds + 0xD6E6, struct.pack('<H', 1))     # the player's club is 1: D1CE[1] is read
        uc.mem_write(ds + 0xD1CE, bytes([d1ce, d1ce]))
        uc.mem_write(ds + 0x0D29, bytes([d29]))
        uc.mem_write(ds + 0xD12A, struct.pack('<HH', draw[0], draw[0]))
        return uc

    def _call(self, uc, entry, words):
        sp = 0xF000
        frame = struct.pack('<HH', 0, t256.SENTINEL_SEG) + b''.join(struct.pack('<H', w) for w in words)
        sp -= len(frame)
        uc.mem_write(SS * 16 + sp, frame)
        for reg, value in ((X.UC_X86_REG_CS, CS), (X.UC_X86_REG_DS, DS), (X.UC_X86_REG_SS, SS),
                           (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_BP, 0)):
            uc.reg_write(reg, value)
        uc.emu_start(CS * 16 + entry, t256.SENTINEL_SEG * 16, count=5000)
        if uc.reg_read(X.UC_X86_REG_CS) != t256.SENTINEL_SEG:
            raise ValueError('the routine did not return')
        return uc.reg_read(X.UC_X86_REG_AX)

    def rating(self, number, player, record, *, d1ce, d29=1, stale=0):
        """`1AE2(number, record)`."""
        uc = self._machine(player=player, record=record, d1ce=d1ce, d29=d29, stale=stale, draw=(1, 0))
        return self._call(uc, 0x1AE2, [REC, DS, number])

    def beats(self, number, player, record, *, d1ce, bound, draw, d29=1, stale=0):
        """`1BD6(record, number)` with `random(bound)` answering `draw`."""
        uc = self._machine(player=player, record=record, d1ce=d1ce, d29=d29, stale=stale, draw=(bound, draw))
        return self._call(uc, 0x1BD6, [REC, DS, number]) & 0xFF


_SET_UP = []


def _set_up_machine():
    if not _SET_UP:
        code = t256.listing_bytes(CS, ['seg_0AB9_14.asm'])
        code.update(t256.listing_bytes(0x1B55, ['seg_1B55_02.asm']))
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for address, byte in code.items():
            uc.mem_write(address, bytes([byte]))
        _SET_UP.append(uc)
    return _SET_UP[0]


def set_up_flag(side, clubs, humans, levels):
    """`0AB9:880A` to `887B`, one pass of `86E9`'s loop: the byte `DS:D1CE[side]` it writes. `1B55:0E7A` runs for real.

    `clubs` are the two words `DS:D6E4`, `humans` the two bytes `DS:DCBA`/`DCBB`, `levels` {club: its record byte +0x37}.
    """
    uc = _set_up_machine()
    ds = DS * 16
    uc.mem_write(ds + 0xD6E4, struct.pack('<HH', *clubs))
    uc.mem_write(ds + 0xDCBA, bytes(humans))
    uc.mem_write(ds + 0xD7C2, struct.pack('<HH', 0, 0x4000))
    for club, level in levels.items():
        uc.mem_write(0x4000 * 16 + club * 0x3E - 7, bytes([level]))
    uc.mem_write(ds + 0xD1CE, b'\xEE\xEE')
    uc.mem_write(SS * 16 + 0xF000 - 3, bytes([side]))
    for reg, value in ((X.UC_X86_REG_CS, CS), (X.UC_X86_REG_DS, DS), (X.UC_X86_REG_SS, SS),
                       (X.UC_X86_REG_BP, 0xF000), (X.UC_X86_REG_SP, 0xEFF0)):
        uc.reg_write(reg, value)
    uc.emu_start(CS * 16 + 0x880A, CS * 16 + 0x887B, count=200)
    if uc.reg_read(X.UC_X86_REG_IP) != 0x887B:
        raise ValueError('the block did not finish')
    return uc.mem_read(ds + 0xD1CE + side, 1)[0]


_FORMATION = []


def formation_offsets(sides, table=None):
    """`0AB9:3155` run whole: `sides` are two lists of eleven current positions (record slots 1 ... 11 of a side);
    the answer is, for each, the eleven (across, along) words it writes at `+0xA`. `table` replaces the 28 bytes at
    `DS:0A3A`."""
    if not _FORMATION:
        code = t256.listing_bytes(CS, ['seg_0AB9_05.asm'])
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for address, byte in code.items():
            uc.mem_write(address, bytes([byte]))
        for at, n in ((0x0D56, 2), (0x0A3A, 28), (0xA338, 2)):
            uc.mem_write(DS * 16 + at, bytes(t256.data_bytes(at, at + n)))
        _FORMATION.append(uc)
    uc = _FORMATION[0]
    ds = DS * 16
    uc.mem_write(ds + 0x0A3A, bytes(table if table is not None else t256.data_bytes(0x0A3A, 0x0A3A + 28)))
    base = uc.mem_read(ds + 0x0D56, 2)
    uc.mem_write(ds + 0xD7BA, struct.pack('<HH', 0, P8))
    for side, positions in enumerate(sides):
        for slot, position in enumerate(positions, 1):
            index = base[side] + slot
            uc.mem_write(P8 * 16 + 8 * index + 6, bytes([position]))
            record = bytearray(25)
            struct.pack_into('<H', record, 0xE, index)
            uc.mem_write(ds + 0xCCEF + 25 * index, bytes(record))
    uc.mem_write(SS * 16 + 0xF000, struct.pack('<H', 0xFFF0))
    for reg, value in ((X.UC_X86_REG_CS, CS), (X.UC_X86_REG_DS, DS), (X.UC_X86_REG_SS, SS),
                       (X.UC_X86_REG_BP, 0xF800), (X.UC_X86_REG_SP, 0xF000), (X.UC_X86_REG_ES, 0)):
        uc.reg_write(reg, value)
    uc.emu_start(CS * 16 + 0x3155, CS * 16 + 0xFFF0, count=5000)
    out = []
    for side in range(2):
        words = []
        for slot in range(1, 12):
            raw = uc.mem_read(ds + 0xCCEF + 25 * (base[side] + slot) + 0xA, 2)
            words.append(struct.unpack('<bb', bytes(raw)))
        out.append(words)
    return out
