"""T630: the season-end, job-offer and saved-game routines run as machine code (Unicorn) from the committed listings' bytes (static/1-0-exe/code, data/; T256's reader).

Every routine runs as listed except: the key read `24BC:0C17` (a scripted key, put where the code puts it; the screen on the display at that moment is kept), the key-waiting test `24BC:0C58` (yes),
the cursor blink `232A:09BF` (it puts the cell back as it found it), DOS (`26B8:00A7` and the `int 21h` of FindFirst/FindNext; a scripted disk), `Halt` (`26C9:0116`: the run ends) and
the routines a run names in `skip` (a return at the entry, the call recorded). Two screens are kept: the display `[DS:DE1E]` (= `DS:DD58`) and the working buffer `[DS:DE22]` (= `DS:DD5C`).
For every byte of either, the harness keeps who wrote it: nothing, the block decoder `24BC:0000` (and which stored screen), or a printer; the copy routines `24BC:01C2` and `26C9:0A12` carry it along."""
import importlib.util
import sys
from pathlib import Path

import unicorn
from unicorn import x86_const as X

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
spec = importlib.util.spec_from_file_location('t630_listing', ROOT / 'runs/T256/oracle.py')
LISTING = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LISTING)

DS_SEG, SS_SEG = LISTING.DS_SEG, LISTING.SS_SEG
PARTS = [(0x01EF, 7), (0x1B55, 12), (0x232A, 2), (0x24BC, 4), (0x26C9, 3), (0x26B8, 1)]
REGIONS = {'video': 0xA000, 'buffer': 0xB000, 'clubs': 0x4000, 'teams': 0x5000, 'names': 0x6000, 'initials': 0x7000, 'staff': 0xC000, 'game': 0xF000, 'other': 0x8000}
POINTERS = {0xD7C2: 'clubs', 0xD7B2: 'teams', 0xDCCC: 'names', 0xDCD4: 'initials', 0xDCC8: 'staff', 0xD7D2: 'game', 0xDE1E: 'video', 0xDE22: 'buffer', 0xDD58: 'video', 0xDD5C: 'buffer',
            0xD7BA: 'other', 0xD7BE: 'other', 0xD7CA: 'other', 0xDCC4: 'other', 0xD7B6: 'other', 0xDCD0: 'other', 0xD7AE: 'other'}
DECODER = (0x24BC * 16, 0x24BC * 16 + 0x0057)
DECODE_CALL = 0x232A * 16 + 0x052F
COPIES = {0x24BC * 16 + 0x01C2: 'retf', 0x26C9 * 16 + 0x0A12: 'retf'}
KEY_READ, KEY_WAITING, BLINK, HALT, MSDOS = 0x24BC * 16 + 0x0C17, 0x24BC * 16 + 0x0C58, 0x232A * 16 + 0x09BF, 0x26C9 * 16 + 0x0116, 0x26B8 * 16 + 0x00A7
STOP_OFF = 0xFFF0
SP0, BP0 = 0xFF00, 0x8000
MAX_STEPS, MAX_WAITS, MAX_DOS = 3000000, 40, 400
_IMAGE = {}
_DATA = []


def image():
    if not _IMAGE:
        for seg, n in PARTS:
            _IMAGE.update(LISTING.listing_bytes(seg, [f'seg_{seg:04X}_{i:02d}.asm' for i in range(1, n + 1)]))
    return _IMAGE


def initial_data():
    if not _DATA:
        _DATA.append(bytes(LISTING.data_bytes(0, 0x10000)))
    return bytearray(_DATA[0])


class Disk:
    """What DOS answers: `files` the names FindFirst gives (in this order), `missing` names whose open fails with 2, `open_errors`/`create_errors` a queue of DOS codes (0: success) used before the
    default, `room` the bytes the disk still takes (None: no limit)."""

    def __init__(self, files=(), missing=(), open_errors=(), create_errors=(), room=None):
        self.files, self.missing = list(files), set(missing)
        self.open_errors, self.create_errors, self.room = list(open_errors), list(create_errors), room


class Machine:
    """One emulator holding the listings."""

    def __init__(self):
        self.runs = []
        for a, b in sorted(image().items()):
            if self.runs and self.runs[-1][0] + len(self.runs[-1][1]) == a:
                self.runs[-1][1].append(b)
            else:
                self.runs.append((a, bytearray([b])))
        self.uc = None
        self.fault = None

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x110000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        for address in (DECODE_CALL, KEY_READ, KEY_WAITING, BLINK, HALT, MSDOS, *COPIES):
            uc.hook_add(unicorn.UC_HOOK_CODE, self._hook, begin=address, end=address)
        for name in ('video', 'buffer'):
            base = REGIONS[name] * 16
            uc.hook_add(unicorn.UC_HOOK_MEM_WRITE, self._write, begin=base, end=base + 0xFFFF)
        uc.hook_add(unicorn.UC_HOOK_INTR, self._intr)
        return uc

    # ------------------------------------------------------------ helpers
    def word(self, linear):
        return int.from_bytes(self.uc.mem_read(linear, 2), 'little')

    def pstr(self, seg, off):
        n = self.uc.mem_read(seg * 16 + off, 1)[0]
        return bytes(self.uc.mem_read(seg * 16 + off + 1, n))

    def arg(self, k):
        """the k-th word above the return address (far: 4 bytes) of the routine being entered"""
        return self.word(SS_SEG * 16 + self.uc.reg_read(X.UC_X86_REG_SP) + 4 + 2 * k)

    def record(self, *call):
        self.calls.append(call)
        if len(self.calls) > MAX_DOS:
            raise RuntimeError('runaway')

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

    def screen(self, name):
        """(bytes, tags) of a screen: 4000 bytes and, per byte, None (never written), ('stored', DS offset) or ('printed',)"""
        base = REGIONS[name] * 16
        return bytes(self.uc.mem_read(base, 4000)), [self.tags.get(base + k) for k in range(4000)]

    # ------------------------------------------------------------ hooks
    def _write(self, uc, access, address, size, value, user):
        pc = uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP)
        if self.copying is not None:
            return
        tag = ('stored', self.block) if DECODER[0] <= pc <= DECODER[1] else ('printed',)
        for k in range(size):
            self.tags[address + k] = tag

    def _end_copy(self):
        if self.copying is not None:
            dst, tags = self.copying
            for k, tag in enumerate(tags):
                if tag is None:
                    self.tags.pop(dst + k, None)
                else:
                    self.tags[dst + k] = tag
            self.copying = None

    def _copied(self, uc, address, size, user):
        self._end_copy()
        uc.hook_del(self.after)
        self.after = None

    def _hook(self, uc, address, size, user):
        try:
            self._dispatch(uc, address)
        except Exception as e:                  # a hook must not raise through Unicorn
            self.fault = f'{type(e).__name__}: {e}'
            uc.emu_stop()

    def _dispatch(self, uc, address):
        if address == DECODE_CALL:
            self.block = self.arg(2)            # the block's offset: above the buffer pointer (two words)
            self.record('052F', self.block)
        elif address in COPIES:
            count, doff, dseg, soff, sseg = (self.arg(k) for k in range(5))
            src, dst = sseg * 16 + soff, dseg * 16 + doff
            self.copying = (dst, [self.tags.get(src + k) for k in range(count)])
            sp = uc.reg_read(X.UC_X86_REG_SP)
            back = self.word(SS_SEG * 16 + sp + 2) * 16 + self.word(SS_SEG * 16 + sp)
            self.after = uc.hook_add(unicorn.UC_HOOK_CODE, self._copied, begin=back, end=back)
        elif address == KEY_WAITING:
            uc.reg_write(X.UC_X86_REG_AX, uc.reg_read(X.UC_X86_REG_AX) & 0xFF00 | 1)
            self.ret(0)
        elif address == BLINK:
            self.ret(6, near=True)
        elif address == HALT:
            self.halted = True
            uc.emu_stop()
        elif address == KEY_READ:
            data, tags = self.screen('video')
            self.waits.append({'video': data, 'tags': tags, 'at': len(self.calls), 'key': self.keys[0] if self.keys else None,
                               'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000))})
            if not self.keys or len(self.waits) > MAX_WAITS:
                self.waiting = True
                uc.emu_stop()
                return
            key = self.keys.pop(0)
            uc.mem_write(DS_SEG * 16 + 0xDE88, key.to_bytes(2, 'little'))
            uc.mem_write(DS_SEG * 16 + 0xDE8A, key.to_bytes(2, 'little'))
            self.record('key', key)
            self.ret(0)
        elif address == MSDOS:
            self._msdos(uc)
            self.ret(4)
        else:
            name, popped, near = self.skip[address]
            first = SS_SEG * 16 + uc.reg_read(X.UC_X86_REG_SP) + (2 if near else 4)
            self.record(name, *[self.word(first + 2 * k) for k in reversed(range(popped // 2))])            # the words pushed, in their order
            self.ret(popped, near)

    def _msdos(self, uc):
        """`MsDos(var regs)`: the register block is AX BX CX DX ... DS at +0xE, flags at +0x12"""
        seg, off = self.arg(1), self.arg(0)
        at = seg * 16 + off
        ax, bx, cx, dx, ds = (self.word(at + k) for k in (0, 2, 4, 6, 14))
        function, carry, disk = ax >> 8, 0, self.disk
        if function in (0x3C, 0x3D):
            path = bytes(uc.mem_read(ds * 16 + dx, 90)).split(b'\0')[0].decode('cp437')
            queue = disk.create_errors if function == 0x3C else disk.open_errors
            code = queue.pop(0) if queue else (2 if function == 0x3D and path in disk.missing else 0)
            self.record('create' if function == 0x3C else 'open', path, code)
            ax, carry = (code, 1) if code else (5, 0)
        elif function == 0x40:
            taken = cx if disk.room is None else min(cx, disk.room)
            if disk.room is not None:
                disk.room -= taken
            self.record('write', cx, taken)
            ax = taken
        elif function == 0x3F:
            self.record('read', cx)
            ax = cx
        elif function == 0x3E:
            self.record('close')
            ax = 0
        else:
            raise RuntimeError(f'DOS function {function:#x}')
        uc.mem_write(at, ax.to_bytes(2, 'little'))
        uc.mem_write(at + 0x12, carry.to_bytes(2, 'little'))

    def _intr(self, uc, intno, user):
        ah = uc.reg_read(X.UC_X86_REG_AH)
        ds, dx = uc.reg_read(X.UC_X86_REG_DS), uc.reg_read(X.UC_X86_REG_DX)
        try:
            if intno != 0x21 or ah not in (0x1A, 0x4E, 0x4F):
                raise RuntimeError(f'interrupt {intno:#x} AH={ah:#x}')
            if ah == 0x1A:
                self.dta = ds * 16 + dx
                return
            if ah == 0x4E:
                self.found = 0
                self.record('find', bytes(uc.mem_read(ds * 16 + dx, 90)).split(b'\0')[0].decode('cp437'))
            if self.found < len(self.disk.files):
                uc.mem_write(self.dta + 0x1E, self.disk.files[self.found].encode('cp437') + b'\0')
                self.found += 1
                uc.reg_write(X.UC_X86_REG_EFLAGS, uc.reg_read(X.UC_X86_REG_EFLAGS) & ~1)
            else:
                uc.reg_write(X.UC_X86_REG_AX, 0x12)
                uc.reg_write(X.UC_X86_REG_EFLAGS, uc.reg_read(X.UC_X86_REG_EFLAGS) | 1)
        except Exception as e:
            self.fault = f'{type(e).__name__}: {e}'
            uc.emu_stop()

    # ------------------------------------------------------------ a run
    def run(self, entry, ds, regions, keys=(), disk=None, skip=(), video=None, buffer=None):
        """`entry` (segment, offset, far, the words pushed); `ds` a 64 KiB image (its far pointers are set here); `regions` {name: bytes}; `skip` [(segment, offset, name, popped, near)].
        Ends when the routine returns, when a key is read and none is left, or at Halt."""
        if self.fault is not None or self.uc is None:
            self.uc = self._build()
        uc = self.uc
        seg, offset, far, pushed = entry
        for address in getattr(self, 'skip', {}):
            uc.hook_del(self.skip_hooks[address])
        self.skip, self.skip_hooks = {}, {}
        for s, o, name, popped, near in skip:
            address = s * 16 + o
            self.skip[address] = (name, popped, near)
            self.skip_hooks[address] = uc.hook_add(unicorn.UC_HOOK_CODE, self._hook, begin=address, end=address)
        uc.ctl_flush_tb()
        if getattr(self, 'after', None) is not None:
            uc.hook_del(self.after)
        self.fault, self.calls, self.waits, self.tags, self.copying, self.block, self.after = None, [], [], {}, None, None, None
        self.halted, self.waiting, self.keys, self.disk, self.dta, self.found = False, False, list(keys), disk or Disk(), 0, 0
        ds = bytearray(ds)
        for at, name in POINTERS.items():
            ds[at:at + 4] = bytes(2) + REGIONS[name].to_bytes(2, 'little')
        uc.mem_write(DS_SEG * 16, bytes(ds))
        for name in REGIONS:
            uc.mem_write(REGIONS[name] * 16, bytes(regions.get(name, b'')).ljust(0x10000, b'\0'))
        if video is not None:
            uc.mem_write(REGIONS['video'] * 16, video)
        if buffer is not None:
            uc.mem_write(REGIONS['buffer'] * 16, buffer)
        uc.mem_write(SS_SEG * 16, bytes((k * 37 % 251 + 1) for k in range(0x10000)))
        back = STOP_OFF.to_bytes(2, 'little') + (seg.to_bytes(2, 'little') if far else b'')
        words = b''.join(w.to_bytes(2, 'little') for w in reversed(pushed))
        sp = SP0 - len(back) - len(words)
        uc.mem_write(SS_SEG * 16 + sp, back + words)
        end = seg * 16 + STOP_OFF
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, 0xE5E5), (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, BP0),
                       (X.UC_X86_REG_AX, 0xBE00), (X.UC_X86_REG_BX, 0xB0B1), (X.UC_X86_REG_CX, 0xBABE), (X.UC_X86_REG_DX, 0xDEAD), (X.UC_X86_REG_SI, 0x5151),
                       (X.UC_X86_REG_DI, 0xD1D1), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(seg * 16 + offset, end, count=MAX_STEPS)
        except unicorn.UcError as e:
            if self.fault is None:
                self.fault = f'{e} at {uc.reg_read(X.UC_X86_REG_CS):04X}:{uc.reg_read(X.UC_X86_REG_IP):04X}'
        self._end_copy()
        if self.fault is not None:
            fault, self.fault, self.uc = self.fault, None, None
            return {'error': fault, 'calls': self.calls}
        returned = uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP) == end
        if not (returned or self.halted or self.waiting):
            self.uc = None
            return {'error': 'did not end', 'calls': self.calls}
        return {'calls': list(self.calls), 'waits': self.waits, 'end': 'halt' if self.halted else 'waiting' if self.waiting else 'returned',
                'ax': uc.reg_read(X.UC_X86_REG_AX), 'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000)), 'video': self.screen('video'), 'buffer': self.screen('buffer'),
                'regions': {n: bytes(uc.mem_read(REGIONS[n] * 16, 0x10000)) for n in ('clubs', 'game', 'staff')}}
