"""T629 (F624): a screen routine run whole as machine code, its cell buffer read at every key it takes.

The code is rebuilt from the bytes of the committed listings. Nothing is stubbed: the screens are drawn by the listing's
own printers and stored-screen decoder, on a made-up state. A key is given at the key reader `24BC:0C17` through the
program's own queue (the count `DS:DE8E`, words from `DS:DE90`); the 80 x 25 cells of the screen `[DS:DD58]` as they
stand there are one capture. When the script of keys is used up the run stops.

For every byte written into the two screen buffers the harness keeps where it came from: the block decoder `24BC:0000`
(the stored screen at that offset of the data segment) or the printing code. A copy between buffers (a `movs`) carries
the origin along.
"""
import ast
import importlib.util
import re
import sys
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t629_listing', ROOT / 'runs/T256/oracle.py')
LISTING = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(LISTING)

DS_SEG, SS_SEG, SENTINEL, SP0 = LISTING.DS_SEG, 0x9000, 0xF000, 0xFF00
SEGMENTS = (0x0006, 0x01EF, 0x06E8, 0x0AB9, 0x1998, 0x1B55, 0x2316, 0x2317, 0x232A, 0x245A, 0x24BC, 0x26B8, 0x26C9)
# the far pointers of the data segment, and the segment each names (offset 0)
REGIONS = {'p8': (0xD7BA, 0x3900), 'p15': (0xD7BE, 0x3D00), 'game': (0xD7D2, 0x4100), 'money': (0xDCC4, 0x4500),
           'clubs': (0xD7C2, 0x4900), 'staff': (0xDCC8, 0x4D00), 'managers': (0xDCCC, 0x6900), 'finance': (0xDCE2, 0x6D00), 'names': (0xD7A2, 0x5100), 'offsets': (0xD7A6, 0x5500),
           'seed': (0xDE84, 0x5900), 'clubnames': (0xD7B2, 0x6500), 'screen': (0xDD58, 0x5D00), 'back': (0xDD5C, 0x6100)}
SIZE = 0x4000
KEY_READ = 0x24BC * 16 + 0x0C17
DECODER = (0x24BC * 16, 0x24BC * 16 + 0x0057)          # `24BC:0000`: its first and last instruction
LOAD_BLOCK = 0x232A * 16 + 0x052F                       # `232A:052F(block, buffer)`
PRINTED = 'P'
# routines whose frame holds a cursor: (the address after `enter`, name)
FRAMES = {0x0AB9 * 16 + 0xC0A7: 'contract', 0x0AB9 * 16 + 0xD5DA: 'menu', 0x01EF * 16 + 0x0B23: 'bid'}
SAVED_LINE = (DS_SEG * 16 + 0xF878, 160)                # `24BC:0568` keeps the message row here
_PSTR = re.compile(r'^([0-9A-F]{4}) +pstr ("(?:[^"\\]|\\.)*")\s*$')


def image():
    out = {}
    for seg in SEGMENTS:
        paths = sorted(LISTING.CODE.glob(f'seg_{seg:04X}_*.asm'))
        out.update(LISTING.listing_bytes(seg, [p.name for p in paths]))
        for path in paths:
            for line in path.read_text().splitlines():
                m = _PSTR.match(line)
                if m:
                    text = ast.literal_eval(m.group(2)).encode('latin-1')
                    for i, b in enumerate(bytes([len(text)]) + text):
                        out[seg * 16 + int(m.group(1), 16) + i] = b
    return out


class Machine:
    def __init__(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        self.runs = []
        for address, byte in sorted(image().items()):
            if self.runs and self.runs[-1][0] + len(self.runs[-1][1]) == address:
                self.runs[-1][1].append(byte)
            else:
                self.runs.append((address, bytearray([byte])))
        self.uc, self.keys, self.shots = uc, [], []
        uc.hook_add(unicorn.UC_HOOK_CODE, self.key_read, None, KEY_READ, KEY_READ)
        uc.hook_add(unicorn.UC_HOOK_CODE, self.load_block, None, LOAD_BLOCK, LOAD_BLOCK)
        for address, name in FRAMES.items():
            uc.hook_add(unicorn.UC_HOOK_CODE, self.frame, name, address, address)
        self.tracked = [(REGIONS[n][1] * 16, SIZE) for n in ('screen', 'back')] + [SAVED_LINE]
        for base, size in self.tracked:
            uc.hook_add(unicorn.UC_HOOK_MEM_WRITE, self.write, None, base, base + size - 1)

    def load_block(self, uc, address, size, _):
        sp = uc.reg_read(X.UC_X86_REG_SP)
        self.block = int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + 8, 2), 'little')

    def frame(self, uc, address, size, name):
        self.frames[name] = uc.reg_read(X.UC_X86_REG_BP)

    def write(self, uc, access, address, size, value, _):
        pc = uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP)
        code = bytes(uc.mem_read(pc, 2))
        if DECODER[0] <= pc <= DECODER[1]:
            origin = [self.block] * size
        elif code[0] in (0xA4, 0xA5) or (code[0] in (0xF2, 0xF3) and code[1] in (0xA4, 0xA5)):   # a copy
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

    def cursor(self, uc):
        """The cursors as they stand: the list's row `DS:037E`, the player screen's item `DS:0CD4`, the contract's field,
        the menu's item and the bid's offer (locals of the frames entered)."""
        ds = lambda off, n: int.from_bytes(uc.mem_read(DS_SEG * 16 + off, n), 'little')

        def local(name, off, n):
            return int.from_bytes(uc.mem_read(SS_SEG * 16 + ((self.frames[name] + off) & 0xFFFF), n), 'little')

        out = {'DS:037E': ds(0x037E, 2), 'DS:0CD4': ds(0x0CD4, 1)}
        if 'contract' in self.frames:
            out['field'] = local('contract', -0x0D, 1)
        if 'menu' in self.frames:
            out['item'] = local('menu', -5, 1)
        if 'bid' in self.frames:
            out['offer'] = local('bid', -8, 4)
        return out

    def key_read(self, uc, address, size, _):
        caller = uc.mem_read(SS_SEG * 16 + uc.reg_read(X.UC_X86_REG_SP), 4)
        base = REGIONS['screen'][1] * 16
        self.shots.append({'screen': bytes(uc.mem_read(base, 4000)), 'cursor': self.cursor(uc),
                           'origin': [self.origin.get(base + k) for k in range(4000)],
                           'caller': f'{int.from_bytes(caller[2:], "little"):04X}:{int.from_bytes(caller[:2], "little"):04X}',
                           'key': None})
        if not self.keys:
            uc.emu_stop()
            return
        key = self.keys.pop(0)
        self.shots[-1]['key'] = key
        uc.mem_write(DS_SEG * 16 + 0xDE8E, (1).to_bytes(2, 'little'))
        uc.mem_write(DS_SEG * 16 + 0xDE90, key.to_bytes(2, 'little'))

    def run(self, routine, words, ds, regions, keys, patches=(), max_steps=20_000_000, near=False):
        """call `routine` ('SSSS:OOOO') with `words` pushed in order; returns the captures and how it ended"""
        uc = self.uc
        for address, data in self.runs:
            uc.mem_write(address, bytes(data))
        uc.mem_write(SENTINEL * 16, b'\xf4')
        uc.mem_write(DS_SEG * 16, ds)
        for address, data in patches:
            uc.mem_write(address, bytes(data))
        uc.mem_write(SS_SEG * 16, bytes(0x10000))
        for name, (_, seg) in REGIONS.items():
            uc.mem_write(seg * 16, regions[name])
        seg, off = (int(part, 16) for part in routine.split(':'))
        sp = SP0
        for word in words:
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        if near:                                    # a near routine: it returns to an offset of its own segment
            stop = seg * 16 + 0xFFF0
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, (0xFFF0).to_bytes(2, 'little'))
        else:
            stop = SENTINEL * 16
            sp -= 4
            uc.mem_write(SS_SEG * 16 + sp, bytes(2) + SENTINEL.to_bytes(2, 'little'))
        for reg, value in ((X.UC_X86_REG_CS, seg), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                           (X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_BP, 0x1234),
                           (X.UC_X86_REG_AX, 0), (X.UC_X86_REG_DX, 0), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, value)
        self.keys, self.shots, self.origin, self.frames, self.block = list(keys), [], {}, {}, None
        uc.emu_start(seg * 16 + off, stop, count=max_steps)
        at = uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP)
        return {'returned': at == stop, 'al': uc.reg_read(X.UC_X86_REG_AX) & 0xFF, 'shots': self.shots,
                'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000))}


def split(screen, origin):
    """A capture as the record keeps it (T628's form): `mask` (25 strings of 80 letters), `cells` and `screens`.

    `.` nothing wrote the cell; a small letter: the cell comes from the stored screen of that letter and nothing printed
    over it; `P`: code and attribute were printed; `C`: the code was printed, the attribute is the stored screen's or was
    never written; `A`: the attribute was printed over a character of a stored screen. `cells` are [row, column, code,
    attribute] (from 1) of the `P`, `C` and `A` cells only, the code of an `A` cell null. `screens` maps each letter to
    the offset of its stored screen in the data segment."""
    letters, mask, cells = {}, [], []
    for row in range(25):
        line = ''
        for col in range(80):
            at = 160 * row + 2 * col
            code, attr = origin[at], origin[at + 1]
            if code is None and attr is None:
                line += '.'
            elif code == PRINTED or attr == PRINTED:
                mark = ('P' if attr == PRINTED else 'C') if code == PRINTED else 'A'
                line += mark
                cells.append([row + 1, col + 1, None if mark == 'A' else screen[at], screen[at + 1]])
            else:
                block = code if code is not None else attr
                line += letters.setdefault(block, chr(ord('a') + len(letters)))
        mask.append(line)
    return {'mask': mask, 'cells': cells, 'screens': {letter: block for block, letter in letters.items()}}


def walk_block(ds, at):
    """The stored screen at `at` (`24BC:0000`'s form: the first cell, the rows, the cells of a row; FFh sets the
    attribute, 0 repeats the last cell): its length in bytes, the places of its character bytes, and the cells
    (offset in cells, character, attribute) it writes."""
    rows, width = ds[at + 2], ds[at + 3]
    first = ds[at] + 256 * ds[at + 1] - 1
    p, attribute, last, places, cells = at + 4, 0, (0, 0), [], []
    for row in range(rows):
        col = 0
        while col < width:
            code = ds[p]
            if code == 0xFF:
                attribute = ds[p + 1]
                p += 2
                code = ds[p]
            if code == 0:
                for _ in range(ds[p + 1]):
                    cells.append((first + 80 * row + col, *last))
                    col += 1
                p += 2
            else:
                last = (code, attribute)
                places.append(p)
                cells.append((first + 80 * row + col, *last))
                col += 1
                p += 1
    return p - at, places, cells
