"""T341: the match engine's substitution-swap check `0AB9:C866` (the two-click swap of a side's players, with its five refusals), run as machine code (as in T256 to T337: rebuilt from the committed listings).

`C866` is a routine nested in a parent: it is given the parent's frame pointer (the static link) and reads and writes the parent's locals (`bp - 0x10` ... `bp - 6`, the far pointer `bp - 8` to the side's list of players). It runs as the listing has it,
with the runtime's `24BC:04C0` (the larger of two longs), `04FA` (the smaller), `0259` (a bit test), `0203` (the swap of two byte runs) and `26C9:0BD2` (the concatenation). What belongs to other findings or to the runtime is replaced by a `ret n`/`retf n`
at its entry that Python watches: it records the arguments and answers from a script: `232A:0098(msg, flag)` (the message and its key wait: a pointer into the code segment is recorded as `('cs', offset)`, the local buffer as the name it
holds followed by the constant at `cs:C850`), `1B55:4F89(w)`, `1B55:44DC(buffer, id)` (writes the next scripted string into the routine's 0x100-byte local) and the near `0AB9:AEB8(team, w, w)`. The whole data segment (64 KiB),
the regions the far pointers of the data segment point at and the parent's frame are rewritten before each run and read back after it. The routine is entered without a trampoline (the return address is `seg:FFFF`).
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


T256 = _load('t341_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
ROWS_SEG, ROWS_SIZE = 0x4000, 0x2000                   # the 8-byte rows `DS:D7BA` points at
ROWS15_SEG, ROWS15_SIZE = 0x4400, 0x4000              # the 15-byte rows `DS:D7BE` points at
TEAMS_SEG, TEAMS_SIZE = 0x4900, 0x4000                # the 0x3E-byte team records `DS:D7C2` points at
TABLE2_SEG, TABLE2_SIZE = 0x4E00, 0x100               # the table `DS:D7D2` points at (its byte +4 is read)
LIST_SEG, LIST_SIZE = 0x4F00, 0x400                   # the list the parent's `bp - 8` points at (words)
FRAME, FRAME_LOW, FRAME_HIGH = 0xF000, 0x10, 8        # the parent's frame: `bp` of the parent, the bytes kept below and above it
POINTERS = {0xD7BA: ROWS_SEG, 0xD7BE: ROWS15_SEG, 0xD7C2: TEAMS_SEG, 0xD7D2: TABLE2_SEG}      # DS offset: the segment of the far pointer (its offset is 0)
DS_SIZE = 0x10000
CONST = 0xC850                                         # `cs:C850`: the string the local buffer is given after the name
STUBS = {       # (segment, offset): (name, the bytes it pops, the words read off the stack, far)
    (0x232A, 0x0098): ('0098', 6, 3, True), (0x1B55, 0x4F89): ('4F89', 2, 1, True), (0x1B55, 0x44DC): ('44DC', 2, 3, True), (0x0AB9, 0xAEB8): ('AEB8', 6, 3, False),
}
ENTRIES = {     # name: (segment, offset, far)
    'C866': (0x0AB9, 0xC866, False),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x0AB9, [f'seg_0AB9_{i:02d}.asm' for i in range(1, 23)]))
        _IMAGE.update(T256.listing_bytes(0x24BC, ['seg_24BC_01.asm']))
        _IMAGE.update(T256.listing_bytes(0x26C9, ['seg_26C9_02.asm']))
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


def with_frame_pointer(frame):
    """The parent's frame window (`FRAME_LOW` bytes below `bp`, `FRAME_HIGH` above) with the far pointer `bp - 8` to the list (the harness writes it; the model's copy carries it too)."""
    frame = bytearray(frame)
    frame[FRAME_LOW - 8:FRAME_LOW - 4] = (0).to_bytes(2, 'little') + LIST_SEG.to_bytes(2, 'little')
    return bytes(frame)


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

    def _pstring(self, uc, seg, off):
        n = uc.mem_read(seg * 16 + off, 1)[0]
        return bytes(uc.mem_read(seg * 16 + off + 1, n))

    def _hook(self, uc, address, size, user):
        if address in self.at:
            name, count, skip = self.at[address]
            sp = uc.reg_read(X.UC_X86_REG_SP)
            bp = uc.reg_read(X.UC_X86_REG_BP)
            w = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + skip + 2 * i, 2), 'little') for i in range(count)]      # the lowest address first: the last pushed
            queue = self.script.get(name, [])
            answer = queue.pop(0) if queue else 0
            if name == '0098':                                              # offset, segment, flag
                if w[1] == 0x0AB9:
                    msg = ('cs', w[0])
                else:
                    text = self._pstring(uc, w[1], w[0])
                    tail = self._pstring(uc, 0x0AB9, CONST)
                    msg = ('name+cs', text[:len(text) - len(tail)], CONST) if text.endswith(tail) else ('?', text)
                call = (name, msg, w[2] & 0xFF)
            elif name == '44DC':                                            # id, offset, segment
                where = 'buf' if (w[2], w[1]) == (SS_SEG, (bp - 0x108) & 0xFFFF) else ('?', w[2], w[1])
                call = (name, where, w[0])
                text = bytes(answer) if queue is not None and answer != 0 else b'\0'
                uc.mem_write(w[2] * 16 + w[1], text)
                answer = 0
            elif name == 'AEB8':
                call = (name, w[2] & 0xFF, w[1], w[0])
            else:
                call = (name, w[0])
            self.calls.append(call)
            uc.reg_write(X.UC_X86_REG_AX, (answer if isinstance(answer, int) else 0) & 0xFFFF)

    def run(self, name, ds=None, rows=b'', rows15=b'', teams=b'', table2=b'', lst=b'', frame=bytes(FRAME_LOW + FRAME_HIGH), script=None, max_steps=200000):
        """`ds` the 64 KiB data segment, the regions the far pointers point at, `frame` the parent's frame window, `script` {stub: [answers]}: numbers, or for `44DC` the strings written."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.script = [], {k: list(v) for k, v in (script or {}).items()}
        uc.mem_write(DS_SEG * 16, bytes(with_pointers(ds)))
        for seg, size, data in ((ROWS_SEG, ROWS_SIZE, rows), (ROWS15_SEG, ROWS15_SIZE, rows15), (TEAMS_SEG, TEAMS_SIZE, teams), (TABLE2_SEG, TABLE2_SIZE, table2), (LIST_SEG, LIST_SIZE, lst)):
            uc.mem_write(seg * 16, bytes(data).ljust(size, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        uc.mem_write(stack_lo + FRAME - FRAME_LOW, with_frame_pointer(frame))
        seg, offset, far = ENTRIES[name]
        sp = 0xFFF0
        sp -= 2
        uc.mem_write(stack_lo + sp, FRAME.to_bytes(2, 'little'))      # the static link: the parent's frame pointer
        start = sp
        end = seg * 16 + 0xFFFF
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
        return {'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + 2, 'calls': list(self.calls), 'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE)),
                'rows': bytes(uc.mem_read(ROWS_SEG * 16, ROWS_SIZE)), 'rows15': bytes(uc.mem_read(ROWS15_SEG * 16, ROWS15_SIZE)), 'teams': bytes(uc.mem_read(TEAMS_SEG * 16, TEAMS_SIZE)),
                'table2': bytes(uc.mem_read(TABLE2_SEG * 16, TABLE2_SIZE)), 'list': bytes(uc.mem_read(LIST_SEG * 16, LIST_SIZE)),
                'frame': bytes(uc.mem_read(stack_lo + FRAME - FRAME_LOW, FRAME_LOW + FRAME_HIGH))}
