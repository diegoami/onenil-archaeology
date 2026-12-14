"""T257: the Return key of the fixture list, `1B55:4119(club)`, run as machine code.

As in T256 the code is rebuilt from the bytes of the committed listings (segments 1B55 and 26C9) and run by Unicorn in
16-bit real mode; here on a crafted game state: the game record `[DS:D7D2]` (its byte 0 is the week), the calendar
`[DS:D7CA]` (174 bytes a club, 3 bytes a week), the club records `[DS:D7C2]` (62 bytes a club) and the two human clubs
`DS:DCBA`, `DS:DCBB`. It returns the byte `+0x3A` of every club record after the call.
"""
import importlib.util
import sys
from pathlib import Path

import unicorn
from unicorn import x86_const as X

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def _load_t256():
    spec = importlib.util.spec_from_file_location('t257_t256_oracle', ROOT / 'runs/T256/oracle.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


T256 = _load_t256()
DS_SEG = T256.DS_SEG
SS_SEG = T256.SS_SEG
SENTINEL_SEG = T256.SENTINEL_SEG
CLUBS = 176
GAME_SEG, GAME_OFF = 0x4000, 0x0010          # the game record (the pointer's offset is not 0: the code must add it)
CAL_SEG, CAL_OFF = 0x5000, 0x0020            # the calendar: 176 * 174 bytes
REC_SEG, REC_OFF = 0x6000, 0x0030            # the club records: 176 * 62 bytes
POINTERS = {'game': 0xD7D2, 'calendar': 0xD7CA, 'records': 0xD7C2}
HUMAN_A, HUMAN_B = 0xDCBA, 0xDCBB
ENTRY = (0x1B55, 0x4119)

_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x1B55, [f'seg_1B55_{i:02d}.asm' for i in range(1, 13)]))
        _IMAGE.update(T256.listing_bytes(0x26C9, [f'seg_26C9_0{i}.asm' for i in range(1, 4)]))
    return _IMAGE


class Fixture:
    """One emulator; `press_return(state, club)` runs `4119(club)` on a state and returns the flags afterwards."""

    def __init__(self):
        addrs = sorted(image())
        self.runs = []
        for a in addrs:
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
        uc.mem_write(SENTINEL_SEG * 16, b'\xf4')
        ds = DS_SEG * 16
        for name, (seg, off) in (('game', (GAME_SEG, GAME_OFF)), ('calendar', (CAL_SEG, CAL_OFF)), ('records', (REC_SEG, REC_OFF))):
            uc.mem_write(ds + POINTERS[name], off.to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
        return uc

    def press_return(self, state, club, max_steps=200000):
        """`state`: dict with `week` (the game record's byte 0), `calendar` (a dict {(club, week): (kind byte, opponent, status byte)}; absent = zeros),
        `flags` (a list of 177 values, index 1..176: the byte +0x3A of each record), `humans` (the two bytes DS:DCBA, DS:DCBB)."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        ds = DS_SEG * 16
        uc.mem_write(GAME_SEG * 16 + GAME_OFF, bytes([state['week']]) + bytes(15))
        cal = bytearray(CLUBS * 174)
        for (c, w), entry in state.get('calendar', {}).items():
            base = 174 * (c - 1) + 3 * (w - 1)
            cal[base:base + 3] = bytes(entry)
        uc.mem_write(CAL_SEG * 16 + CAL_OFF, bytes(cal))
        recs = bytearray(CLUBS * 62)
        for c in range(1, CLUBS + 1):
            recs[62 * (c - 1) + 0x3A] = state['flags'][c]
        uc.mem_write(REC_SEG * 16 + REC_OFF, bytes(recs))
        uc.mem_write(ds + HUMAN_A, bytes([state['humans'][0], state['humans'][1]]))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        sp = 0xFFF0
        for w in (club, SENTINEL_SEG, 0):       # the argument, then the far return address (CS, IP)
            sp -= 2
            uc.mem_write(stack_lo + sp, w.to_bytes(2, 'little'))
        uc.reg_write(X.UC_X86_REG_SS, SS_SEG)
        uc.reg_write(X.UC_X86_REG_SP, sp)
        uc.reg_write(X.UC_X86_REG_DS, DS_SEG)
        uc.reg_write(X.UC_X86_REG_ES, DS_SEG)
        uc.reg_write(X.UC_X86_REG_CS, ENTRY[0])
        uc.reg_write(X.UC_X86_REG_BP, 0)
        try:
            uc.emu_start(ENTRY[0] * 16 + ENTRY[1], SENTINEL_SEG * 16, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (SENTINEL_SEG, 0):
            return {'error': 'did not return'}
        if uc.reg_read(X.UC_X86_REG_SP) != 0xFFF0:
            return {'error': f'stack {uc.reg_read(X.UC_X86_REG_SP):#x}'}
        out = bytes(uc.mem_read(REC_SEG * 16 + REC_OFF, CLUBS * 62))
        # nothing but the byte +0x3A of a record may have changed (the check below reads all of it)
        changed = [i for i in range(len(out)) if out[i] != recs[i] and i % 62 != 0x3A]
        if changed:
            return {'error': f'other bytes changed: {changed[:5]}'}
        return {'flags': [0] + [out[62 * (c - 1) + 0x3A] for c in range(1, CLUBS + 1)],
                'game': bytes(uc.mem_read(GAME_SEG * 16 + GAME_OFF, 16)),
                'calendar_unchanged': bytes(uc.mem_read(CAL_SEG * 16 + CAL_OFF, CLUBS * 174)) == bytes(cal)}
