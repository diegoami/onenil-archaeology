"""T489: the rules of 14 routines of the Turbo Pascal screen unit `245A` (the run-time's Crt unit; a model, checked against the routines' machine code).

`rule(name, regs, args, ds, regions, script)` returns {'regs': the registers after (ax bx cx dx si di bp es), 'popped': the bytes `retf n` pops, 'calls': the calls to the stubs and the interrupts in order, 'ds', 'regions', 'cf'}
or {'error': 'divide'} when the division `div cx` of `003B` overflows (the run-time's error 200 on a fast machine). `regs` are the registers on entry (the others: the harness's), `args` the words pushed (first pushed first).
The BIOS calls are answered from `script['10']`, `['16']`, `['21']` (dicts of the registers they leave; `zf` the zero flag of the keyboard status call); the timer byte `0040:006C` from `script['tick']`
(each read takes the next byte, which stays in the BIOS area). `ds` is the data segment: `DE06` ... `DE18` are the unit's variables (the attribute `DE0C`, the window `DE0E` (left, top) and `DE10` (right, bottom), the pending
key `DE17`, the break flag `DE18`), `A522` holds the BIOS segment 0x40; `regions['bios']` is the BIOS data area, `regions['records']` the memory at segment 0x6000 (the text-file records and the line buffer).
"""
DS_SEG, UNIT = 0x2864, 0x245A
LEFT, RIGHT, BOTTOM, ATTRIBUTE, BREAK, KEY, MODE = 0xDE0E, 0xDE10, 0xDE11, 0xDE0C, 0xDE18, 0xDE17, 0xDE06
TICK, VIDEO = 0x6C, 0x87                     # 0040:006C the timer, 0040:0087 the video control byte
NAMES = ('ax', 'bx', 'cx', 'dx', 'si', 'di', 'bp', 'es')


class Stop(Exception):
    pass


class Divide(Exception):
    pass


class Machine:
    def __init__(self, regs, sp, ds, regions, script):
        self.r = {k: regs[k] & 0xFFFF for k in NAMES}
        self.sp = sp
        self.ds = bytearray(ds)
        self.bios = bytearray(bytes(regions['bios']).ljust(0x100, b'\0'))
        self.records = bytearray(bytes(regions['records']).ljust(0x400, b'\0'))
        self.queue = {k: list(v) for k, v in script.items()}
        self.calls = []

    def get(self, name):
        reg = name[0] + 'x'
        return self.r[reg] >> 8 if name[1] == 'h' else self.r[reg] & 0xFF

    def set(self, name, value):
        reg = name[0] + 'x'
        if name[1] == 'h':
            self.r[reg] = (self.r[reg] & 0xFF) | (value & 0xFF) << 8
        else:
            self.r[reg] = (self.r[reg] & 0xFF00) | (value & 0xFF)

    def word(self, at):
        return self.ds[at] | self.ds[at + 1] << 8

    def put(self, memory, at, value):
        """A word written low byte first."""
        memory[at], memory[at + 1] = value & 0xFF, value >> 8 & 0xFF

    def interrupt(self, number, ds=DS_SEG):
        r = self.r
        self.calls.append(('int', number, r['ax'], r['bx'], r['cx'], r['dx'], ds, r['es']))
        queue = self.queue.get(f'{number:02X}', [])
        if not queue:
            raise Stop
        self.zf = 0
        for k, v in queue.pop(0).items():
            if k == 'zf':
                self.zf = v
            else:
                r[k] = v & 0xFFFF

    def tick(self):
        queue = self.queue.get('tick', [])
        if queue:
            head = queue[0]
            if isinstance(head, int):
                queue.pop(0)
                self.bios[TICK] = head & 0xFF
            else:                                    # (byte, n): the byte for the next n reads
                self.bios[TICK] = head[0] & 0xFF
                if head[1] <= 1:
                    queue.pop(0)
                else:
                    queue[0] = (head[0], head[1] - 1)
        return self.bios[TICK]

    def c614(self):
        saved = {k: self.r[k] for k in ('si', 'di', 'bp', 'es')}
        self.interrupt(0x10)
        self.r.update(saved)

    def c503(self):
        self.set('ah', 3)
        self.set('bh', 0)
        self.c614()

    def c50a(self):
        self.set('ah', 2)
        self.set('bh', 0)
        self.c614()

    def c4e2(self):
        r = self.r
        self.set('dh', self.get('dh') + 1)
        if self.get('dh') <= self.ds[BOTTOM]:
            return
        self.set('dh', self.get('dh') - 1)
        saved = r['cx'], r['dx']
        r['ax'] = 0x601
        self.set('bh', self.ds[ATTRIBUTE])
        r['cx'] = self.word(LEFT)
        r['dx'] = self.word(RIGHT)
        self.c614()
        r['cx'], r['dx'] = saved

    def c489(self):
        r = self.r
        saved = r['bx'], r['cx'], r['dx'], r['es'], r['ax']
        self.c503()
        r['ax'] = saved[4]
        char = self.get('al')
        if char == 7:
            self.set('ah', 0xE)
            self.c614()
        elif char == 8:
            if self.get('dl') != self.ds[LEFT]:
                self.set('dl', self.get('dl') - 1)
        elif char == 0xD:
            self.set('dl', self.ds[LEFT])
        elif char == 0xA:
            self.c4e2()
        else:
            self.set('ah', 9)
            self.set('bl', self.ds[ATTRIBUTE])
            self.set('bh', 0)
            r['cx'] = 1
            kept = r['dx']
            self.c614()
            r['dx'] = kept
            self.set('dl', self.get('dl') + 1)
            if self.get('dl') > self.ds[RIGHT]:
                self.set('dl', self.ds[LEFT])
                self.c4e2()
        self.c50a()
        r['bx'], r['cx'], r['dx'], r['es'] = saved[:4]

    def c482(self):
        self.set('al', 0xD)
        self.c489()
        self.set('al', 0xA)
        self.c489()

    def c000(self):
        self.calls.append(('0116', 0xFF))                   # `mov ax, 0xff` then the run-time's halt (the stub returns)
        self.r['ax'] = 0xFF

    def c14e(self):
        if self.ds[BREAK] == 0:
            return
        self.ds[BREAK] = 0
        while True:
            self.set('ah', 1)
            self.interrupt(0x16)
            if self.zf:
                break
            self.set('ah', 0)
            self.interrupt(0x16)
        self.set('al', 0x5E)
        self.c489()
        self.set('al', 0x43)
        self.c489()
        self.c482()
        self.c000()

    def c31a(self):
        self.set('al', self.ds[KEY])
        self.ds[KEY] = 0
        if self.get('al') == 0:
            self.set('ah', 0)
            self.interrupt(0x16)
            if self.get('al') == 0:
                self.ds[KEY] = self.get('ah')
                if self.get('ah') == 0:
                    self.set('al', 3)
        self.c14e()

    def c0f0(self):
        r = self.r
        self.set('ah', 0xF)
        self.c614()
        kept = r['ax']
        r['ax'] = 0x1130
        self.set('bh', 0)
        self.set('dl', 0)
        self.c614()
        r['ax'] = kept
        self.set('cl', 0)
        if self.get('dl') == 0:
            self.set('dl', 0x18)
            if self.get('al') <= 3:
                self.set('cl', 1)
        self.set('dh', self.get('dl'))
        self.set('dl', self.get('ah') - 1)
        self.set('ah', 1 if self.get('dh') > 0x18 else 0)
        self.ds[0xDE0A], self.ds[0xDE0B] = self.get('al'), self.get('ah')
        self.ds[0xDE14], self.ds[0xDE15] = self.get('dl'), self.get('dh')
        self.ds[0xDE09] = self.get('cl')
        self.ds[0xDE08] = 1
        r['ax'] = 0
        self.ds[LEFT] = self.ds[LEFT + 1] = 0
        self.ds[RIGHT], self.ds[RIGHT + 1] = self.get('dl'), self.get('dh')

    def c0a3(self):
        r = self.r
        self.bios[VIDEO] &= 0xFE
        r['es'] = 0x40
        if self.get('al') != 7 and self.get('al') >= 4:
            self.set('al', 3)
        kept = r['ax']
        self.set('ah', 0)
        self.c614()
        r['ax'] = kept
        if self.get('ah') == 0:
            return
        r['ax'] = 0x1112
        self.set('bl', 0)
        self.c614()
        r['ax'] = 0x1130
        self.set('bh', 0)
        self.set('dl', 0)
        self.c614()
        if self.get('dl') != 0x2A:
            return
        self.bios[VIDEO] |= 1
        r['ax'] = 0x100
        r['cx'] = 0x600
        self.c614()
        self.set('ah', 0x12)
        self.set('bl', 0x20)
        self.c614()

    def c2c6(self):
        r = self.r
        while True:
            value = (r['dx'] << 16 | r['ax']) - 1
            borrow = value < 0
            value &= 0xFFFFFFFF
            r['ax'], r['dx'] = value & 0xFFFF, value >> 16
            if borrow:
                self.cf = 1
                return
            seen = self.tick()
            if self.get('bl') != seen:
                self.cf = int(bool((self.get('bl') - seen) & 0x100))        # the borrow of BL - byte
                return

    def c03b(self):
        r = self.r
        self.set('ah', 0xF)
        self.c614()
        if self.get('al') != 7 and self.get('al') > 3:
            r['ax'] = ord('\x03')                 # mode 3 (written as a character: any mode above 3 is folded to 3 by 00A3)
            self.c0a3()
        self.c0f0()
        self.set('ah', 8)
        self.set('bh', 0)
        self.c614()
        self.set('al', self.get('ah') & 0x7F)
        self.ds[0xDE16] = self.ds[ATTRIBUTE] = self.get('al')
        self.ds[0xDE07] = self.ds[KEY] = self.ds[BREAK] = 0
        self.ds[MODE] = 1
        r['es'] = 0x40
        r['di'] = TICK
        self.set('bl', self.tick())
        while self.get('bl') == self.tick():
            pass
        self.set('bl', self.tick())
        r['ax'] = 0xFFE4
        r['dx'] = 0xFFFF
        self.c2c6()
        r['ax'] = ~r['ax'] & 0xFFFF
        r['dx'] = ~r['dx'] & 0xFFFF
        r['cx'] = 0x37
        dividend = r['dx'] << 16 | r['ax']
        if dividend // 0x37 > 0xFFFF:
            raise Divide
        r['ax'] = dividend // 0x37                          # the remainder in DX is overwritten at once
        self.put(self.ds, 0xDE12, r['ax'])
        r['dx'], r['ax'] = 0x138, 0x251B
        self.interrupt(0x21, UNIT)

    def memory(self, segment):
        return self.ds if segment == DS_SEG else self.records

    def c33c(self, args, sp):
        r = self.r
        segment, offset = args
        m = self.memory(segment)
        r['bx'] = sp
        r['di'] = offset
        r['ax'] = (offset + 0x80) & 0xFFFF
        self.put(m, offset + 2, 0xD7B0)
        self.put(m, offset + 4, 0x80)
        self.put(m, offset + 0xC, r['ax'])
        self.put(m, offset + 0xE, segment)
        self.put(m, offset + 0x10, 0x367)
        self.put(m, offset + 0x12, UNIT)
        m[offset + 0x30] = 0

    def c39f(self, args):
        r = self.r
        segment, offset = args
        m = self.records
        w = lambda at: m[at] | m[at + 1] << 8
        r['dx'] = (w(offset + 4) - 2) & 0xFFFF
        r['si'] = w(offset + 8)
        base = w(offset + 0xC)
        r['es'], r['di'] = w(offset + 0xE), base
        r['bx'] = 0
        while True:
            self.ds[KEY] = 0
            self.c31a()
            r['cx'] = 1
            key = self.get('al')
            if key in (8, 0x13):
                self.erase()
                continue
            if key == 4:
                self.copy()
                continue
            r['cx'] = 0
            if key in (0x1B, 1):
                self.erase()
            elif key == 6:
                self.copy()
            elif key == 0x1A:
                if self.ds[0xDE07] != 0:
                    m[(base + r['bx']) & 0xFFFF] = key
                    r['bx'] = (r['bx'] + 1) & 0xFFFF
                    break
            elif key == 0xD:
                self.c482()
                self.put(m, base + r['bx'], 0x0A0D)
                r['bx'] = (r['bx'] + 2) & 0xFFFF
                break
            elif key >= 0x20 and r['bx'] != r['dx']:
                m[base + r['bx']] = key
                r['bx'] = (r['bx'] + 1) & 0xFFFF
                self.c489()
                r['si'] = max(r['si'], r['bx'])
        r['es'], r['di'] = segment, offset
        r['ax'] = 0
        self.put(m, offset + 8, 0)
        self.put(m, offset + 0xA, r['bx'])

    def erase(self):
        r = self.r
        while r['bx'] != 0:
            self.set('al', 8)
            self.c489()
            self.set('al', 0x20)
            self.c489()
            self.set('al', 8)
            self.c489()
            r['bx'] = (r['bx'] - 1) & 0xFFFF
            r['cx'] = (r['cx'] - 1) & 0xFFFF
            if r['cx'] == 0:
                break

    def copy(self):
        r = self.r
        m = self.records
        while r['bx'] != r['si']:
            self.set('al', m[(r['di'] + r['bx']) & 0xFFFF])
            if self.get('al') < 0x20:
                break
            self.c489()
            r['bx'] = (r['bx'] + 1) & 0xFFFF
            r['cx'] = (r['cx'] - 1) & 0xFFFF
            if r['cx'] == 0:
                break

    def c00d(self, sp):
        r = self.r
        self.c03b()
        inside = sp - 10                                    # SP inside 033C: after `push bp`, the two pushed words and the far return
        self.c33c([DS_SEG, 0xF926], inside)
        self.calls.append(('056C', 0xF926, DS_SEG))
        self.c33c([DS_SEG, 0xFA26], inside)
        self.calls.append(('0571', 0xFA26, DS_SEG))


def rule(name, regs, args, ds, regions, script):
    sp0 = 0xFFF0 - 2 * len(args) - 4                   # the far routines' SP on entry (the harness's stack): 000D and 033C use it
    m = Machine(regs, sp0, ds, regions, script)
    popped = 0
    try:
        if name == '0000':
            m.c000()
        elif name == '000D':
            m.c00d(sp0)
        elif name == '003B':
            m.c03b()
        elif name == '00A3':
            m.c0a3()
        elif name == '00F0':
            m.c0f0()
        elif name == '014E':
            m.c14e()
        elif name == '02C6':
            m.c2c6()
        elif name == '031A':
            m.c31a()
        elif name == '033C':
            m.c33c(args, sp0)
            popped = 4
        elif name == '039F':
            m.c39f(args)
            popped = 4
        elif name == '0482':
            m.c482()
        elif name == '0489':
            m.c489()
        elif name == '04E2':
            m.c4e2()
        elif name == '0503':
            m.c503()
        elif name == '050A':
            m.c50a()
        elif name == '0614':
            m.c614()
        else:
            raise ValueError(name)
    except Divide:
        return {'error': 'divide'}
    except Stop:
        return {'error': 'script exhausted'}
    return {'regs': dict(m.r), 'popped': popped, 'calls': m.calls, 'ds': m.ds, 'regions': {'records': bytes(m.records), 'bios': bytes(m.bios)}, 'cf': getattr(m, 'cf', None) if name == '02C6' else None}
