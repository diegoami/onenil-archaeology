"""T259: the squad browser `0AB9:AD43` and the squad screen `01EF:0F98`, run as machine code (as in T256 to T258: the code is rebuilt from the committed listings).

The routines that draw (`0AB9:AC87`), copy the buffer to the display (`26C9:0A12`), wait for a key (`232A:099B`) and open the bid screen
(`01EF:0D49`) are replaced by a `retf`/`ret` at their entry that Python watches: the draw and the copy are recorded with the state the real
ones would read (the cursor `DS:037E`, the flag `DS:9A2A`), the key reader writes the next key of a script into the key word `DS:DE88`, the bid
screen records its argument. Everything else (the loop, the chooser `232A:0EC4`/`0E60`, the stepper `24BC:048C`/`042B`, the mode choice) runs as the listing has it.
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


T256 = _load('t259_t256_oracle', ROOT / 'runs/T256/oracle.py')
T257 = _load('t259_t257_oracle', ROOT / 'runs/T257/oracle.py')
DS_SEG, SS_SEG, SENTINEL_SEG = T256.DS_SEG, T256.SS_SEG, T256.SENTINEL_SEG
CURSOR, TOGGLE, KEY, KEY_SAVED, FLAG_8606, HUMANS = 0x037E, 0x9A2A, 0xDE88, 0xDE8A, 0x8606, 0xDCB9
GAME_SEG, GAME_OFF = T257.GAME_SEG, T257.GAME_OFF
REC_SEG, REC_OFF = T257.REC_SEG, T257.REC_OFF
CLUBS = 176
STUBS = {       # name: (segment, offset, the instruction that replaces the routine's first bytes, how the arguments lie at the entry)
    'draw': (0x0AB9, 0xAC87, b'\xca\x06\x00'),         # AC87(record far, mode word), retf 6, reached by `push cs; call`
    'copy': (0x26C9, 0x0A12, b'\xca\x0a\x00'),         # the buffer copy, retf 0xA
    'key': (0x232A, 0x099B, b'\xcb'),                  # the key reader, retf
    'bid': (0x01EF, 0x0D49, b'\xc2\x02\x00'),          # the bid screen (player id), a near ret 2
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x0AB9, [f'seg_0AB9_{i:02d}.asm' for i in range(1, 23)]))
        _IMAGE.update(T256.listing_bytes(0x01EF, [f'seg_01EF_{i:02d}.asm' for i in range(1, 8)]))
        _IMAGE.update(T256.listing_bytes(0x232A, ['seg_232A_01.asm', 'seg_232A_02.asm']))
        _IMAGE.update(T256.listing_bytes(0x24BC, [f'seg_24BC_0{i}.asm' for i in range(1, 5)]))
        _IMAGE.update(T256.listing_bytes(0x26C9, [f'seg_26C9_0{i}.asm' for i in range(1, 4)]))
    return _IMAGE


class Squad:
    def __init__(self):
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
        uc.mem_write(SENTINEL_SEG * 16, b'\xf4')
        self.at = {}
        for name, (seg, off, code) in STUBS.items():
            uc.mem_write(seg * 16 + off, code)
            self.at[seg * 16 + off] = name
        ds = DS_SEG * 16
        for name, (seg, off) in (('game', (GAME_SEG, GAME_OFF)), ('records', (REC_SEG, REC_OFF))):
            uc.mem_write(ds + T257.POINTERS[name], off.to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        return uc

    def _word(self, uc, offset):
        return int.from_bytes(uc.mem_read(SS_SEG * 16 + uc.reg_read(X.UC_X86_REG_SP) + offset, 2), 'little')

    def _hook(self, uc, address, size, user):
        name = self.at.get(address)
        if name is None:
            return
        ds = DS_SEG * 16
        if name == 'draw':
            self.events.append(('draw', self._word(uc, 4) & 0xFF, self._word(uc, 6), uc.mem_read(ds + CURSOR, 1)[0], uc.mem_read(ds + TOGGLE, 1)[0]))
        elif name == 'copy':
            self.events.append(('copy',))
        elif name == 'bid':
            self.events.append(('bid', self._word(uc, 2)))
        elif name == 'key':
            if not self.keys:
                self.events.append(('out of keys',))
                uc.emu_stop()
                return
            key = self.keys.pop(0)
            uc.mem_write(ds + KEY, key.to_bytes(2, 'little'))

    def _state(self, uc, state):
        ds = DS_SEG * 16
        uc.mem_write(ds + CURSOR, bytes([state.get('cursor', 1)]))
        uc.mem_write(ds + TOGGLE, bytes([state.get('toggle', 0)]))
        uc.mem_write(ds + KEY, (0).to_bytes(2, 'little'))
        uc.mem_write(ds + FLAG_8606, bytes([state.get('flag8606', 0)]))
        uc.mem_write(ds + HUMANS, bytes(8))
        for m, club in state.get('humans', {}).items():
            uc.mem_write(ds + HUMANS + m, bytes([club]))
        uc.mem_write(GAME_SEG * 16 + GAME_OFF, bytes([0, 0, 0, 0, state.get('manager', 1)]) + bytes(11))
        recs = bytearray(CLUBS * 62)
        for club, players in state.get('squads', {}).items():
            for i, p in enumerate(players):
                recs[62 * (club - 1) + 2 * i:62 * (club - 1) + 2 * i + 2] = p.to_bytes(2, 'little')
        uc.mem_write(REC_SEG * 16 + REC_OFF, bytes(recs))

    def run(self, entry, args, state, keys, max_steps=500000):
        """`entry` (segment, offset) of a far routine, `args` the words pushed before the far return address (first pushed first)."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.events, self.keys = [], list(keys)
        self._state(uc, state)
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        sp = 0xFFF0
        for w in list(args) + [SENTINEL_SEG, 0]:
            sp -= 2
            uc.mem_write(stack_lo + sp, (w & 0xFFFF).to_bytes(2, 'little'))
        uc.reg_write(X.UC_X86_REG_SS, SS_SEG)
        uc.reg_write(X.UC_X86_REG_SP, sp)
        uc.reg_write(X.UC_X86_REG_DS, DS_SEG)
        uc.reg_write(X.UC_X86_REG_ES, DS_SEG)
        uc.reg_write(X.UC_X86_REG_CS, entry[0])
        uc.reg_write(X.UC_X86_REG_BP, 0)
        try:
            uc.emu_start(entry[0] * 16 + entry[1], SENTINEL_SEG * 16, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if self.events and self.events[-1] == ('out of keys',):
            return {'error': 'out of keys', 'events': self.events}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (SENTINEL_SEG, 0):
            return {'error': 'did not return', 'events': self.events}
        ds = DS_SEG * 16
        return {'events': self.events, 'cursor': uc.mem_read(ds + CURSOR, 1)[0], 'toggle': uc.mem_read(ds + TOGGLE, 1)[0],
                'key': int.from_bytes(uc.mem_read(ds + KEY, 2), 'little'), 'sp': uc.reg_read(X.UC_X86_REG_SP)}

    def browser(self, record_club, mode, state, keys):
        """`AD43(record, mode)` on the record of the club `record_club` (the pointer a caller makes: `[DS:D7C2] + 62 (club - 1)`)."""
        off = REC_OFF + 62 * (record_club - 1)
        return self.run((0x0AB9, 0xAD43), [REC_SEG, off, mode], state, keys)

    def screen(self, club, state, keys):
        """`01EF:0F98(club)`, the squad screen."""
        return self.run((0x01EF, 0x0F98), [club], state, keys)
