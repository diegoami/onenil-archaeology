"""T394: the rules of three routines (models, checked against the machine code): `0AB9:ADD0(a, b)`, `1B55:0258(frame)` and `1B55:02A9(string, frame)`.

`rule(name, args, regions, frame, words, rows8, rets, effects)` returns a dict: `value` (None), `regions` (the data segment's windows after the call), `frame` (the parent's frame bytes after the call) and
`calls`: the calls to the routines that are not part of the batch, `(stub name, the words it pops in the order pushed)` in the order made; `26B8:0000`'s entry ends with the hex of the 13 bytes at the
stack address it is given. `args` are the words pushed in order, `frame` the parent's frame bytes (from the pointer - 0x42 up to the pointer + 2), `words` / `rows8` the memory the far pointers reach,
`rets` each stub's answers (the value in AX, taken in turn; 0 when the list is out), `effects` the bytes of the data segment a stub writes at its successive calls (`(offset, byte)`).
"""
DS = 0x2864
SS = 0x9000
CS_1B55 = 0x1B55
POPS = {        # the routines outside the batch: the number of words each pops
    '01C2': 5, '052F': 4, '724A': 2, '44DC': 1, '030C': 7, '041B': 7, '19A6': 1, '0C58': 0, '099B': 0, '0BFE': 4, '0B91': 4, '0B6D': 5, '26B8:0000': 5, '26B8:003E': 2,
}


class Machine:
    def __init__(self, regions, frame, words, rows8, rets, effects):
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.frame = bytearray(frame)
        self.words, self.rows8 = bytes(words), bytes(rows8)
        self.rets = {k: list(v) for k, v in rets.items()}
        self.effects = {k: [list(e) for e in v] for k, v in effects.items()}
        self.calls = []

    def b(self, a):
        return self.mem[a & 0xFFFF]             # a KeyError: the address is outside the windows

    def w(self, a):
        return self.b(a) | self.b(a + 1) << 8

    def stub(self, name, *words):
        assert len(words) == POPS[name]
        self.calls.append((name,) + tuple(x & 0xFFFF for x in words))
        script = self.rets.get(name)
        value = script.pop(0) if script else 0
        queue = self.effects.get(name)
        if queue:
            for off, byte in queue.pop(0):
                self.mem[off] = byte
        return value

    def counter(self):
        """The frame word at the pointer - 2: the count of lines."""
        return int.from_bytes(self.frame[0x40:0x42], 'little')

    # ---------------------------------------------------------------- ADD0(a, b)

    def rADD0(self, a, b):
        local, text = 0xFF48, 0xFE48                   # [bp - 0xa0] and [bp - 0x1a0]: the harness's frame pointer 0xFFE8 (two arguments) minus 0xA0 and 0x1A0
        top = self.w(0xDD58) + 0xF00
        self.stub('01C2', self.w(0xDD5A), top, SS, local, 0xA0)
        self.stub('052F', DS, 0x2EB8, DS, 0xDD5C)
        for line, who, column in (('030C', a, 0x1D), ('041B', b, 0x26)):
            answer = self.stub('724A', who, self.rows8[8 * who + 6])
            self.stub('44DC', who)
            self.stub(line, answer, SS, text, 0x19, column, DS, 0xDD5C)
        self.stub('01C2', self.w(0xDD5E), self.w(0xDD5C) + 0xF00, self.w(0xDD5A), top, 0xA0)
        self.stub('19A6', 2)
        if self.stub('0C58') & 0xFF != 0:
            self.stub('099B')
        self.stub('01C2', SS, local, self.w(0xDD5A), top, 0xA0)

    # ---------------------------------------------------------------- 0258(frame)

    def r0258(self, pointer, local):
        at = 0x40                                      # the frame word at the pointer - 2
        count = self.counter() + 1
        self.frame[at:at + 2] = (count & 0xFFFF).to_bytes(2, 'little')
        answer = self.stub('0BFE', CS_1B55, 0x256, SS, pointer - 0x24)
        self.stub('0B91', SS, pointer - 0x24, 1, answer - 1)
        self.stub('0B6D', SS, local, SS, pointer + 13 * count - 0x257, 0xC)

    # ---------------------------------------------------------------- 02A9(segment, offset, frame)

    def r02A9(self, offset, pointer):
        length = min(self.words[offset], 0xC)
        text = (bytes([length]) + self.words[offset + 1:offset + 1 + length]).ljust(13, b'\0')
        self.stub('26B8:0000', SS, 0xFFD8, 0x20, SS, pointer - 0x42)
        self.calls[-1] += (text.hex(),)
        while self.w(0xF924) == 0 and self.counter() < 0x28:
            self.r0258(pointer, 0xFED2)
            self.stub('26B8:003E', SS, pointer - 0x42)


def rule(name, args, regions, frame, words, rows8, rets, effects):
    m = Machine(regions, frame, words, rows8, rets, effects)
    if name == 'ADD0':
        m.rADD0(*args)
    elif name == '0258':
        m.r0258(args[0], 0xFEEA)
    else:
        m.r02A9(args[1], args[2])
    return {'value': None, 'calls': m.calls, 'frame': bytes(m.frame) if name != 'ADD0' else b'', 'regions': {lo: bytes(m.mem[lo + i] for i in range(n)) for lo, n in m.sizes.items()}}
