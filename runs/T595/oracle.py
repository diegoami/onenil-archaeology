"""T595: the rating moves of a result `1998:1126`, the gate `1B55:284E`, the winner of a cup round `72D6` and the staff raise `4A8F`, run as machine code.

The code is rebuilt from the bytes of the committed listings (T256's reader, plus its double-quoted strings). Every callee runs as listed except
four that other findings run or read: the two-leg winner `1B55:1ADA`, the winner's payment `4B1C` (F350), the congratulations `6F7F` (F487) and `34B1`.
A stub records its words and pops them as its `retf n` does; `1ADA` answers from the script.
"""
import ast
import importlib.util
import re
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t595_listing', ROOT / 'runs/T256/oracle.py')
LISTING = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LISTING)

DS_SEG, SS_SEG, SENTINEL = LISTING.DS_SEG, 0x9000, 0xF000
HOLE = 0xF000                # where a near return goes: nothing is written there, the run stops on reaching it
SP0 = 0xFF00
CODE_SEG = 0x1B55
# name: (the pointer variable in the data segment, the segment it names); all lie above the 64 KiB of the data segment
REGIONS = {'p8': (0xD7BA, 0x3900), 'p15': (0xD7BE, 0x4100), 'clubs': (0xD7C2, 0x4900), 'game': (0xD7D2, 0x5100), 'money': (0xDCC4, 0x5900),
           'schedule': (0xD7CA, 0x6100), 'staff': (0xDCC8, 0x6900), 'log': (0xDCDC, 0x7100), 'seed': (0xDE84, 0x7900), 'results': (0xD7CE, 0x8100)}
SIZE = 0x8000
# (segment, offset): (name, the words pushed)
STUBS = {(0x1B55, 0x1ADA): ('1ADA', 3), (0x1B55, 0x4B1C): ('4B1C', 2), (0x1B55, 0x6F7F): ('6F7F', 2), (0x1B55, 0x34B1): ('34B1', 3)}
FRAME = 0x8000


_PSTR = re.compile(r'^([0-9A-F]{4}) +pstr ("(?:[^"\\]|\\.)*")\s*$')


def image():
    out = {}
    for seg in (0x1998, 0x1B55, 0x232A, 0x24BC, 0x26C9):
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
        self.uc, self.mem, self.calls, self.answers, self.fault = uc, Memory(uc), [], (), None
        for seg, off in STUBS:
            at = seg * 16 + off
            uc.hook_add(unicorn.UC_HOOK_CODE, self.stub, (seg, off), at, at)

    def stub(self, uc, address, size, key):
        try:
            sp = uc.reg_read(X.UC_X86_REG_SP)
            word = lambda off: int.from_bytes(self.mem.read(SS_SEG, off, 2), 'little')
            back_ip, back_cs = word(sp), word(sp + 2)
            name, n = STUBS[key]
            args = [word(sp + 4 + 2 * (n - 1 - k)) for k in range(n)]           # in push order
            self.calls.append([name, *args])
            if name == '1ADA':
                uc.reg_write(X.UC_X86_REG_AX, self.answers[0] if self.answers else 0)
            uc.reg_write(X.UC_X86_REG_SP, (sp + 4 + 2 * n) & 0xFFFF)
            uc.reg_write(X.UC_X86_REG_CS, back_cs)
            uc.reg_write(X.UC_X86_REG_IP, back_ip)
        except Exception as e:                    # a fault inside a hook is lost: keep it for the run to raise
            self.fault = e
            uc.emu_stop()

    def run(self, seg, offset, far, words, ds, ss, regions, answers, max_steps=2_000_000):
        """call `seg:offset` with `words` pushed in order; ds, ss and the regions are whole before the run"""
        uc = self.uc
        uc.mem_write(DS_SEG * 16, ds)
        uc.mem_write(SS_SEG * 16, ss)
        for name, (_, at) in REGIONS.items():
            uc.mem_write(at * 16, regions[name])
        sp = SP0
        for w in words:
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, w.to_bytes(2, 'little'))
        back = bytes(2) + SENTINEL.to_bytes(2, 'little') if far else HOLE.to_bytes(2, 'little')
        sp -= len(back)
        uc.mem_write(SS_SEG * 16 + sp, back)
        until = SENTINEL * 16 if far else seg * 16 + HOLE              # nothing is written at the near hole
        for reg, value in ((X.UC_X86_REG_CS, seg), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG), (X.UC_X86_REG_SS, SS_SEG),
                           (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_BP, 0x1234), (X.UC_X86_REG_AX, 0), (X.UC_X86_REG_DX, 0), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, value)
        self.calls, self.answers, self.fault = [], tuple(answers), None
        uc.emu_start(seg * 16 + offset, until, count=max_steps)
        if self.fault:
            raise self.fault
        at = uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP)
        return {'returned': at == until, 'popped': (uc.reg_read(X.UC_X86_REG_SP) - sp) & 0xFFFF,
                'ds_reg': uc.reg_read(X.UC_X86_REG_DS), 'bp': uc.reg_read(X.UC_X86_REG_BP), 'calls': self.calls,
                'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000)),
                **{name: bytes(uc.mem_read(seg * 16, SIZE)) for name, (_, seg) in REGIONS.items()}}
