"""T603: plain readings of `232A:1194`, `121C`, `1250` and `1284`."""

FIXED = {3: 0x0D92, 5: 0x0DA1, 8: 0x0DB4, 0x25: 0x0DC6, 0x64: 0x0DD2, 0x65: 0x0DFC, 0x96: 0x0E09, 0x99: 0x0E32, 0x9C: 0x0E42, 0xA0: 0x0E52,
         0xA1: 0x0E65}


class World:
    """the data segment and the buffer, writable, with the environment of the stubbed units"""

    def __init__(self, oracle, ds, regions, script, cs):
        self.o, self.cs = oracle, cs
        self.ds = bytearray(ds)
        self.r = {name: bytearray(data) for name, data in regions.items()}
        self.env = oracle.Env(script, None)
        self.al = None

    def word(self, at):
        return self.ds[at] | self.ds[at + 1] << 8

    def put(self, at, value):
        self.ds[at:at + 2] = (value & 0xFFFF).to_bytes(2, 'little')

    def text(self, at):
        return bytes(self.ds[at + 1:at + 1 + self.ds[at]])

    def halt(self):
        self.env.record('halt', 0)
        raise self.o.Halt


def message_text(w, name, code):
    """`0E82(name, code)`: the text of a DOS error; none for the codes 0 and 1"""
    if code in (0, 1):
        return None
    if code == 2:
        return name + w.cs(0x0D87)
    if code in FIXED:
        return w.cs(FIXED[code])
    return w.cs(0x0E77) + str(code).encode()


def open_10a4(w, name, mode):
    """`10A4` (F586): the DOS open or create with its messages; asked again while the drive is not ready"""
    loud = w.ds[0xA3F1]
    if loud:
        w.env.record('05C8', (w.cs(0x1077) + name)[:80].hex(), w.ds[0xA334])
    w.ds[0xDF08:0xDF09 + len(name)] = bytes([len(name)]) + name
    while True:
        ax, flags = w.env.take('open', (5, 0))
        w.env.record('open', mode, 0, name.split(b'\0')[0].hex())
        if flags & 1:
            w.put(0xDF04, 0)
            w.put(0xDF02, ax)
        else:
            w.put(0xDF02, 0)
            w.put(0xDF04, ax)
        if not loud:
            return
        if w.word(0xDF02) != 0x98:
            text = message_text(w, w.text(0xDF08), w.word(0xDF02))
            if text is not None:
                w.env.record('066F', text.hex())
            return
        w.env.record('0784', w.cs(0x1080).hex())
        if not w.env.take('0784', 0) & 0xFF:
            return


def open_1250(w, name):
    """`1250(name)`: whether the file opens for reading and writing"""
    open_10a4(w, name[:80], 0x3D02)
    w.al = int(not w.word(0xDF02))


def create_121c(w, name):
    """`121C(name)`: whether the file could be made anew; asked again while the drive is not ready, question or not"""
    while True:
        open_10a4(w, name[:80], 0x3C00)
        if w.word(0xDF02) != 0x98:
            break
    w.al = int(not w.word(0xDF02))


def retry_1194(w, stop):
    """`1194(stop)`: after a failed transfer, whether to try again; a refusal ends the program when `stop` is not 0"""
    w.al = 0
    error = w.word(0xDF02)
    if not error:
        return
    if error != 0xFF:
        w.env.record('06E5', w.cs(0x118A, 0x232A).hex())
        if w.env.take('06E5', 0) & 0xFF:
            w.al = 1
            return
    if stop & 0xFF:
        w.halt()


def load_1284(w, name, dest, size):
    """`1284(name, dest, size)`: read up to `size` bytes of the file to `dest` and close it; answers whether it opened"""
    name = name[:80]
    open_10a4(w, name, 0x3D02)
    w.al = int(not w.word(0xDF02))
    if not w.al:
        return
    if w.ds[0xA3F1]:
        w.env.record('05C8', (w.cs(0x1380) + name)[:80].hex(), w.ds[0xA334])
    handle = w.word(0xDF04)
    if size and handle:
        w.env.record('read', handle, size, dest[0], dest[1])
        ax, flags, data = w.env.take('read', (0, 0, b''))
        buf = w.r['buffer']
        buf[dest[1]:dest[1] + len(data[:size])] = data[:size]
        w.put(0xDF00, min(ax, size) if ax else size)
        if flags & 1:
            w.put(0xDF02, ax)
    if handle:
        w.env.record('close', 0x3E, handle)
        w.env.take('close', None)                   # the reply changes nothing here
