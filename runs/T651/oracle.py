"""T651 (F646): the new game run as machine code from the program's own entry, its screens read at every key.

The code is rebuilt from the bytes of the committed listings and runs from `0000:001E`: the two last initialisation
calls, the opening question `1B55:0CF2`, the builder `01EF:3CDA` and the manager loop `0006:0B57`, to `0000:0048`, where
the weekly loop would start. The printers and the stored-screen decoder are the listing's. Stood in for: DOS (a scripted
directory and scripted files), the memory allocator `24BC:1485` (the blocks are put at fixed places, the sizes those
of `2317:0000`), the blinking cursor `232A:09BF` (returns at once: no cursor cell is drawn) and the program's exit
`26C9:0116` (the run ends). A key is put where the key reader `24BC:0C17` would put it; the screen on the display at
that moment is one capture. A run can be kept at a wait and taken up again (`snapshot`, `resume`).

For every byte written into the screen buffers the harness keeps where it came from (`runs/T629/oracle.py`'s way): the
block decoder `24BC:0000` (the stored screen at that offset of the data segment) or the printing code."""
import importlib.util
import struct
import sys
from pathlib import Path

import unicorn
from unicorn import x86_const as X

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t651_t629_oracle', ROOT / 'runs/T629/oracle.py')
BASE = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(BASE)
BASE.SEGMENTS = (0x0000,) + BASE.SEGMENTS
LISTING, walk_block, split = BASE.LISTING, BASE.walk_block, BASE.split
DS_SEG, SS_SEG = 0x2864, 0x9000
DS = DS_SEG * 16
ENTRY, STOP = 0x1E, 0x48

# every block the program allocates at its start (`2317:0000`, its sizes), the screen buffers, and the players' name
# pool (allocated by the league loader: its size is the file's)
POINTERS = {0xD7A6: 0x1EA4, 0xD7AA: 0xF51, 0xD7AE: 0xF51, 0xD7B2: 0xB00, 0xD7B6: 0xB0, 0xD7BA: 0x7A88, 0xD7BE: 0xE5BF,
            0xD7C2: 0x2AA0, 0xD7C6: 0x840, 0xD7CA: 0x77A0, 0xD7CE: 0x27E0, 0xD7D2: 0xF7, 0xDCB6: 0x60, 0xDCBC: 0x6EA,
            0xDCC0: 0x1FA0, 0xDCC4: 0xBC, 0xDCC8: 0xFA4, 0xDCCC: 0x2B03, 0xDCD0: 0x3E9, 0xDCD4: 0x3E9, 0xDCDC: 0x1D0,
            0xDCE2: 0x4674, 0xD7A2: 0x8000, 0xD092: 0xFA0, 0xDD58: 0xFA0, 0xDD5C: 0xFA0, 0xDD60: 0x2000}


def _segments():
    at, out = 0x3A00, {}
    for pointer, size in POINTERS.items():
        out[pointer] = at
        at += (size + 31) // 16
    assert at < SS_SEG
    return out


SEGS = _segments()
SCREEN, BUFFER = SEGS[0xDD58] * 16, SEGS[0xDD5C] * 16
KEY_READ, ALLOC, BLINK, HALT = 0x24BC0 + 0x0C17, 0x24BC0 + 0x1485, 0x232A0 + 0x09BF, 0x26C90 + 0x0116
DECODER = (0x24BC0, 0x24BC0 + 0x0057)
LOAD_BLOCK = 0x232A0 + 0x052F
# the routines whose frames hold a cursor: (the address after `enter`, name)
FRAMES = {0x0006 * 16 + 0x07A5: 'browser', 0x1B55 * 16 + 0x1C9D: 'nations'}
# where a screen begins (a routine's entry; `0803` is the top of the browser's loop): what the next wait is for
PLACES = {0x1B55 * 16 + 0x0CF2: 'opening', 0x1B55 * 16 + 0x05D8: 'season list', 0x1B55 * 16 + 0x0BA1: 'players',
          0x0006 * 16 + 0x0803: 'club browser', 0x0006 * 16 + 0x0AA0: 'manager name',
          0x1B55 * 16 + 0x1C99: 'nationality', 0x0AB9 * 16 + 0xAD43: 'squad', 0x24BC0 + 0x0702: 'message'}
SAVED_LINE = (DS + 0xF878, 160)
PRINTED = 'P'
_IMAGE = []


def image():
    if not _IMAGE:
        _IMAGE.append(BASE.image())
    return _IMAGE[0]


def data():
    return bytearray(LISTING.data_bytes(0, 0x10000))


class Machine:
    def __init__(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        self.uc = uc
        self.runs = []
        for address, byte in sorted(image().items()):
            if self.runs and self.runs[-1][0] + len(self.runs[-1][1]) == address:
                self.runs[-1][1].append(byte)
            else:
                self.runs.append((address, bytearray([byte])))
        for address, hook in ((KEY_READ, self.key_read), (ALLOC, self.alloc), (BLINK, self.blink), (HALT, self.halt),
                              (LOAD_BLOCK, self.load_block)):
            uc.hook_add(unicorn.UC_HOOK_CODE, hook, None, address, address)
        for address, name in FRAMES.items():
            uc.hook_add(unicorn.UC_HOOK_CODE, self.frame, name, address, address)
        for address, name in PLACES.items():
            uc.hook_add(unicorn.UC_HOOK_CODE, self.place, name, address, address)
        self.tracked = [(SCREEN, 0xFA0), (BUFFER, 0xFA0), SAVED_LINE, (SEGS[0xDD60] * 16, 0x2000),
                        (SEGS[0xD092] * 16, 0xFA0)]
        for base, size in self.tracked:
            uc.hook_add(unicorn.UC_HOOK_MEM_WRITE, self.write, None, base, base + size - 1)
        uc.hook_add(unicorn.UC_HOOK_INTR, self.dos)

    # ---- helpers -----------------------------------------------------------------------------------------------
    def word(self, linear):
        return int.from_bytes(self.uc.mem_read(linear, 2), 'little')

    def ret(self, popped, near=False):
        uc = self.uc
        sp = uc.reg_read(X.UC_X86_REG_SP)
        ip = self.word(SS_SEG * 16 + sp)
        if near:
            uc.reg_write(X.UC_X86_REG_SP, sp + 2 + popped)
        else:
            uc.reg_write(X.UC_X86_REG_CS, self.word(SS_SEG * 16 + sp + 2))
            uc.reg_write(X.UC_X86_REG_SP, sp + 4 + popped)
        uc.reg_write(X.UC_X86_REG_IP, ip)

    def carry(self, on):
        flags = self.uc.reg_read(X.UC_X86_REG_EFLAGS)
        self.uc.reg_write(X.UC_X86_REG_EFLAGS, flags | 1 if on else flags & ~1)

    def ds(self, offset, size=1):
        return int.from_bytes(self.uc.mem_read(DS + offset, size), 'little')

    def local(self, name, offset, size=1):
        return int.from_bytes(self.uc.mem_read(SS_SEG * 16 + ((self.frames[name] + offset) & 0xFFFF), size), 'little')

    # ---- hooks -------------------------------------------------------------------------------------------------
    def load_block(self, uc, address, size, _):
        sp = uc.reg_read(X.UC_X86_REG_SP)
        self.block = self.word(SS_SEG * 16 + sp + 8)

    def place(self, uc, address, size, name):
        self.where = name

    def frame(self, uc, address, size, name):
        self.frames[name] = uc.reg_read(X.UC_X86_REG_BP)

    def write(self, uc, access, address, size, value, _):
        pc = uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP)
        code = bytes(uc.mem_read(pc, 2))
        if DECODER[0] <= pc <= DECODER[1]:
            origin = [self.block] * size
        elif code[0] in (0xA4, 0xA5) or (code[0] in (0xF2, 0xF3) and code[1] in (0xA4, 0xA5)):      # a copy
            source = uc.reg_read(X.UC_X86_REG_DS) * 16 + uc.reg_read(X.UC_X86_REG_SI)
            if any(base <= source < base + n for base, n in self.tracked):
                origin = [self.origin.get(source + k) for k in range(size)]
            else:
                origin = [PRINTED] * size
        else:
            origin = [PRINTED] * size
        for k in range(size):
            if origin[k] is None:
                self.origin.pop(address + k, None)
            else:
                self.origin[address + k] = origin[k]

    def blink(self, uc, address, size, _):
        self.ret(6, near=True)

    def halt(self, uc, address, size, _):
        self.halted = True
        uc.emu_stop()

    def alloc(self, uc, address, size, _):
        sp = uc.reg_read(X.UC_X86_REG_SP)
        wanted, offset = self.word(SS_SEG * 16 + sp + 4), self.word(SS_SEG * 16 + sp + 6)
        assert wanted <= POINTERS[offset], (wanted, offset)
        uc.mem_write(DS + offset, struct.pack('<HH', 0, SEGS[offset]))
        self.ret(6)

    def capture(self, kind):
        state = self.state()
        self.shots.append({'screen': bytes(self.uc.mem_read(SCREEN, 4000)), 'cursor': state, 'kind': kind, 'key': None,
                           'on': self.where,
                           'origin': [self.origin.get(SCREEN + k) for k in range(4000)]})

    def state(self):
        """The cursors as they stand: the season list's bar and top (`DS:0EAA`, `0EAC`), the players' choice
        (`DS:0F04`), the browser's page and cursor (locals), the middle box's view (`DS:0D90`), the points for a win
        (`DS:DCE0`), the nationality list's first name and row (locals), the manager being asked and the clubs."""
        game = SEGS[0xD7D2] * 16
        out = {'season': [self.ds(0x0EAA), self.ds(0x0EAC, 2)], 'players': self.ds(0x0F04), 'view': self.ds(0x0D90),
               'win': self.ds(0xDCE0), 'manager': self.uc.mem_read(game + 4, 1)[0],
               'humans': self.uc.mem_read(game + 3, 1)[0], 'clubs': [self.ds(0xDCBA), self.ds(0xDCBB)],
               'nation': [self.ds(0xDCD8), self.ds(0xDCDA, 2)]}
        out['nationalities'] = [self.uc.mem_read(SEGS[0xDCD0] * 16 + self.word(game + 3 + 2 * m), 1)[0] for m in (1, 2)]
        if 'browser' in self.frames:
            out['browser'] = [self.local('browser', -8, 2), self.local('browser', -0x0D)]
        if 'nations' in self.frames:
            out['list'] = [self.local('nations', -4, 2), self.local('nations', -5)]
        return out

    def key_read(self, uc, address, size, _):
        self.capture('wait')
        if not self.keys:
            uc.emu_stop()
            return
        key = self.keys.pop(0)
        self.shots[-1]['key'] = key
        uc.mem_write(DS + 0xDE88, key.to_bytes(2, 'little'))
        uc.mem_write(DS + 0xDE8A, key.to_bytes(2, 'little'))
        self.ret(0)

    def dos(self, uc, number, _):
        try:
            self.int21(uc, number)
        except Exception as error:                  # a hook must not raise through Unicorn
            self.fault = f'{type(error).__name__}: {error}'
            uc.emu_stop()

    def int21(self, uc, number):
        ax, bx, cx, dx, ds = (uc.reg_read(r) for r in (X.UC_X86_REG_AX, X.UC_X86_REG_BX, X.UC_X86_REG_CX,
                                                       X.UC_X86_REG_DX, X.UC_X86_REG_DS))
        ah = ax >> 8
        if number != 0x21:
            raise RuntimeError(f'interrupt {number:02X}')
        name = lambda: bytes(uc.mem_read(ds * 16 + dx, 80)).split(b'\0')[0].decode('cp437').split('\\')[-1].upper()
        if ah == 0x19:
            uc.reg_write(X.UC_X86_REG_AX, ax & 0xFF00 | 2)
        elif ah == 0x1A:
            self.dta = ds * 16 + dx
        elif ah in (0x4E, 0x4F):
            if ah == 0x4E:
                self.found = 0
                self.capture('find')
            names = list(self.files)
            if self.found < len(names):
                uc.mem_write(self.dta + 0x1E, names[self.found].encode() + b'\0')
                self.found += 1
                uc.reg_write(X.UC_X86_REG_AX, 0)
                self.carry(False)
            else:
                uc.reg_write(X.UC_X86_REG_AX, 0x12)
                self.carry(True)
        elif ah == 0x3D:
            opened = name()
            self.opened.append(opened)
            if opened in self.files:
                self.handle = [opened, 0]
                uc.reg_write(X.UC_X86_REG_AX, 5)
                self.carry(False)
            else:
                uc.reg_write(X.UC_X86_REG_AX, 2)
                self.carry(True)
        elif ah == 0x3F:
            opened, at = self.handle
            got = self.files[opened][at:at + cx]
            self.handle[1] += len(got)
            uc.mem_write(ds * 16 + dx, got)
            uc.reg_write(X.UC_X86_REG_AX, len(got))
            self.carry(False)
        elif ah == 0x3E:
            self.carry(False)
        elif ah == 0x2A:                            # the date, fixed: the builder seeds its draws from the clock
            uc.reg_write(X.UC_X86_REG_CX, 1996)
            uc.reg_write(X.UC_X86_REG_DX, 0x0801)
        elif ah == 0x2C:
            uc.reg_write(X.UC_X86_REG_CX, 0x0C1E)
            uc.reg_write(X.UC_X86_REG_DX, 0x1E32)
        else:
            raise RuntimeError(f'DOS function {ah:02X}')

    # ---- runs --------------------------------------------------------------------------------------------------
    def start(self, files, keys, patches=(), max_steps=400_000_000):
        """The new game from the entry, with `files` ({name: bytes}, in the order DOS gives them) in the folder."""
        uc = self.uc
        uc.mem_write(0, bytes(0x100000))
        for address, run in self.runs:
            uc.mem_write(address, bytes(run))
        ds = data()
        for pointer, segment in SEGS.items():
            ds[pointer:pointer + 4] = struct.pack('<HH', 0, segment)
        for pointer, screen in ((0xDE1E, 0xDD58), (0xDE22, 0xDD5C)):
            ds[pointer:pointer + 4] = struct.pack('<HH', 0, SEGS[screen])
        ds[0xDE82:0xDE84] = struct.pack('<H', 24 * 80 + 1)          # the message row's first cell (`24BC:1A25`)
        ds[0xE0DC:0xE0DE] = struct.pack('<H', 80)
        ds[0xF872:0xF874] = struct.pack('<H', 25)
        ds[0xE0DA] = 1
        # T708: what `24BC:1EEE`, not run here, does for the draws (F503 rule 7): the seed pointer `DS:DE84` := `DS:A51C`, and the
        # clock's CX:DX (the fixed time `int21` gives) at `A51C`. Without it every draw ran on the code word at address 0.
        ds[0xDE84:0xDE88] = struct.pack('<HH', 0xA51C, DS_SEG)
        ds[0xA51C:0xA520] = struct.pack('<HH', 0x0C1E, 0x1E32)
        uc.mem_write(DS, bytes(ds))
        for address, changed in patches:
            uc.mem_write(address, bytes(changed))
        for reg, value in ((X.UC_X86_REG_CS, 0), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                           (X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, 0xFF00), (X.UC_X86_REG_BP, 0x1234),
                           (X.UC_X86_REG_AX, 0), (X.UC_X86_REG_DX, 0), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, value)
        self.files, self.opened, self.handle, self.dta, self.found = dict(files), [], None, 0, 0
        self.origin, self.frames, self.block, self.halted, self.fault = {}, {}, None, False, None
        self.where = None
        return self._go(ENTRY, keys, max_steps)

    def _go(self, address, keys, max_steps):
        uc = self.uc
        self.keys, self.shots = list(keys), []
        uc.emu_start(address, STOP, count=max_steps)
        if self.fault:
            raise RuntimeError(self.fault)
        at = uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP)
        ended = 'halt' if self.halted else 'weekly loop' if at == STOP else 'waiting' if at == KEY_READ else None
        if ended is None:
            raise RuntimeError(f'stopped at {at:05X}')
        return {'ended': ended, 'shots': self.shots, 'keys_left': len(self.keys), 'opened': list(self.opened),
                'state': self.state()}

    def snapshot(self):
        """Keep the machine as it stands at a wait."""
        return {'memory': bytes(self.uc.mem_read(0, 0x100000)), 'context': self.uc.context_save(),
                'python': (dict(self.files), list(self.opened), self.handle and list(self.handle), self.dta, self.found,
                           dict(self.origin), dict(self.frames), self.block, self.where)}

    def resume(self, kept, keys, max_steps=400_000_000):
        """Take up a kept machine at its wait with `keys`; the first capture is the screen it waits on."""
        self.uc.mem_write(0, kept['memory'])
        self.uc.context_restore(kept['context'])
        files, opened, handle, self.dta, self.found, origin, frames, self.block, self.where = kept['python']
        self.files, self.opened, self.handle = dict(files), list(opened), handle and list(handle)
        self.origin, self.frames, self.halted, self.fault = dict(origin), dict(frames), False, None
        return self._go(KEY_READ, keys, max_steps)
