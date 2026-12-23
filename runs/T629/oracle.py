"""T629 (F624): a screen routine run whole as machine code, its cell buffer read at every key it takes.

The code is rebuilt from the bytes of the committed listings. Nothing is stubbed: the screens are drawn by the listing's
own printers and stored-screen decoder, on a made-up state. A key is given at the key reader `24BC:0C17` through the
program's own queue (the count `DS:DE8E`, words from `DS:DE90`); the 80 x 25 cells of the screen `[DS:DD58]` as they
stand there are one capture. When the script of keys is used up the run stops.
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

    def key_read(self, uc, address, size, _):
        caller = uc.mem_read(SS_SEG * 16 + uc.reg_read(X.UC_X86_REG_SP), 4)
        self.shots.append({'screen': bytes(uc.mem_read(REGIONS['screen'][1] * 16, 4000)),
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
        self.keys, self.shots = list(keys), []
        uc.emu_start(seg * 16 + off, stop, count=max_steps)
        at = uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP)
        return {'returned': at == stop, 'al': uc.reg_read(X.UC_X86_REG_AX) & 0xFF, 'shots': self.shots,
                'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000))}


def grid(screen):
    """25 lines of 80 characters (code page 437, NUL as a blank) and, per row, the attribute runs [length, byte]."""
    text, colours = [], []
    for row in range(25):
        cells = screen[row * 160:row * 160 + 160]
        text.append(bytes(c or 32 for c in cells[0::2]).decode('cp437'))
        runs = []
        for attribute in cells[1::2]:
            if runs and runs[-1][1] == attribute:
                runs[-1][0] += 1
            else:
                runs.append([1, attribute])
        colours.append(runs)
    return {'text': text, 'colours': colours}
