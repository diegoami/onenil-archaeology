"""T537: ten routines of segment `1B55` (the staff lines, the averages, the club and team panels, the chairman's money) run as machine code.

The code is rebuilt from the bytes of the committed listings (T256's reader, plus its double-quoted strings). Every callee runs as listed except the
screen writers (`232A:041B`, `030C`, `039D`, `052F`, `0283`, `0203`), the money printer `1B55:101E`, the team ratings `1B55:50EB` and the player's
value `1B55:485D`, which record their arguments and pop them as their `retf n` does; `485D` answers `value_of(id)`.
"""
import ast
import importlib.util
import re
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t537_listing', ROOT / 'runs/T256/oracle.py')
LISTING = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LISTING)

DS_SEG, SS_SEG, SENTINEL = LISTING.DS_SEG, 0x9000, 0xF000
HOLE = 0xF000                # where a near return goes: nothing is written there, the run stops on reaching it
SP0 = 0xFF00
CODE_SEG = 0x1B55
# the pointer variables of the data segment and the segment each one names (offset 0); all lie above the 64 KiB of the data segment
REGIONS = {'p8': (0xD7BA, 0x3900), 'p15': (0xD7BE, 0x4100), 'clubs': (0xD7C2, 0x4900), 'names': (0xD7B2, 0x5100), 'screen': (0xDD5C, 0x5900),
           'staff': (0xDCC8, 0x6100), 'people': (0xDCCC, 0x6900), 'initials': (0xDCD4, 0x7100), 'home': (0xDCD0, 0x7900),
           'nation': (0xD7B6, 0x8100), 'game': (0xD7D2, 0xA000), 'managers': (0xDCC4, 0xA800)}
SIZE = 0x8000
FRAME = 0x8000
# (segment, offset): the stack arguments in push order (s a pointer to a string, p a pointer, w a word of which the low byte counts, W a whole word)
STUBS = {(0x232A, 0x041B): 'wswwp', (0x232A, 0x039D): 'swwp', (0x232A, 0x052F): 'pp', (0x232A, 0x0283): 'swwp', (0x232A, 0x030C): 'wswwp', (0x232A, 0x0203): 'www',
         (0x1B55, 0x101E): 'WWww', (0x1B55, 0x50EB): 'Www', (0x1B55, 0x485D): 'W'}


def value_of(pid):
    return pid * 100003 & 0xFFFFFFFF


_PSTR = re.compile(r'^([0-9A-F]{4}) +pstr ("(?:[^"\\]|\\.)*")\s*$')


def image():
    out = {}
    for seg in (0x1B55, 0x232A, 0x24BC, 0x26C9):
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


class Memory:
    def __init__(self, uc):
        self.uc = uc

    def write(self, seg, off, data):
        for i, b in enumerate(data):
            self.uc.mem_write(seg * 16 + ((off + i) & 0xFFFF), bytes([b]))

    def read(self, seg, off, n):
        return bytes(self.uc.mem_read(seg * 16 + ((off + i) & 0xFFFF), 1)[0] for i in range(n))


class Machine:
    def __init__(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for address, byte in image().items():
            uc.mem_write(address, bytes([byte]))
        uc.mem_write(SENTINEL * 16, b'\xf4')
        self.uc, self.mem, self.calls, self.fault = uc, Memory(uc), [], None
        for seg, off in STUBS:
            at = seg * 16 + off
            uc.hook_add(unicorn.UC_HOOK_CODE, self.stub, (seg, off), at, at)

    def stub(self, uc, address, size, key):
        try:
            sp = uc.reg_read(X.UC_X86_REG_SP)
            word = lambda off: int.from_bytes(self.mem.read(SS_SEG, off, 2), 'little')
            back_ip, back_cs, at, args = word(sp), word(sp + 2), sp + 4, []
            for kind in reversed(STUBS[key]):
                if kind in 'wW':
                    # the screen writers take bytes: their high byte is stale where the code pushes AX after `mov al`
                    args.append(word(at) & (0xFF if kind == 'w' else 0xFFFF))
                    at += 2
                    continue
                off, seg = word(at), word(at + 2)
                at += 4
                if kind == 'p':
                    args.append([seg, off])
                else:
                    args.append(self.mem.read(seg, off + 1, self.mem.read(seg, off, 1)[0]).hex())
            self.calls.append([f'{key[0]:04X}:{key[1]:04X}'] + args[::-1])
            if key == (0x1B55, 0x485D):
                value = value_of(args[0])
                uc.reg_write(X.UC_X86_REG_AX, value & 0xFFFF)
                uc.reg_write(X.UC_X86_REG_DX, value >> 16)
            uc.reg_write(X.UC_X86_REG_SP, at & 0xFFFF)
            uc.reg_write(X.UC_X86_REG_CS, back_cs)
            uc.reg_write(X.UC_X86_REG_IP, back_ip)
        except Exception as e:                    # a fault inside a hook is lost: keep it for the run to raise
            self.fault = e
            uc.emu_stop()

    def run(self, offset, far, words, ds, ss, regions, max_steps=2_000_000):
        """call `06E8:offset` with `words` pushed in order; ds, ss and the regions are whole before the run"""
        uc = self.uc
        uc.mem_write(DS_SEG * 16, ds)
        uc.mem_write(SS_SEG * 16, ss)
        for name, (_, seg) in REGIONS.items():
            uc.mem_write(seg * 16, regions[name])
        sp = SP0
        for w in words:
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, w.to_bytes(2, 'little'))
        back = bytes(2) + SENTINEL.to_bytes(2, 'little') if far else HOLE.to_bytes(2, 'little')
        sp -= len(back)
        uc.mem_write(SS_SEG * 16 + sp, back)
        until = SENTINEL * 16 if far else CODE_SEG * 16 + HOLE          # nothing is written at the near hole
        for reg, value in ((X.UC_X86_REG_CS, CODE_SEG), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG), (X.UC_X86_REG_SS, SS_SEG),
                           (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_BP, 0x1234), (X.UC_X86_REG_AX, 0), (X.UC_X86_REG_DX, 0), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, value)
        self.calls, self.fault = [], None
        uc.emu_start(CODE_SEG * 16 + offset, until, count=max_steps)
        if self.fault:
            raise self.fault
        at = uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP)
        return {'returned': at == until, 'popped': (uc.reg_read(X.UC_X86_REG_SP) - sp) & 0xFFFF, 'ds_reg': uc.reg_read(X.UC_X86_REG_DS),
                'bp': uc.reg_read(X.UC_X86_REG_BP), 'calls': self.calls,
                'ret': uc.reg_read(X.UC_X86_REG_DX) << 16 | uc.reg_read(X.UC_X86_REG_AX), 'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000)),
                'ss': bytes(uc.mem_read(SS_SEG * 16 + FRAME - 0x20, 0x40)), **{name: bytes(uc.mem_read(seg * 16, SIZE)) for name, (_, seg) in REGIONS.items()}}
