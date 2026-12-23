"""T591: plain readings of the file open `24BC:10A4` and `1341` and of the start's screen set-up `232A:12C0`."""

FIXED = {3: 0x0D92, 5: 0x0DA1, 8: 0x0DB4, 0x25: 0x0DC6, 0x64: 0x0DD2, 0x65: 0x0DFC, 0x96: 0x0E09, 0x99: 0x0E32, 0x9C: 0x0E42,
         0xA0: 0x0E52, 0xA1: 0x0E65}


class World:
    """the data segment and the regions, writable, with the environment of the stubbed units"""

    def __init__(self, oracle, ds, regions, script, cs):
        self.o, self.cs = oracle, cs
        self.ds = bytearray(ds)
        self.r = {name: bytearray(data) for name, data in regions.items()}
        self.env = oracle.Env(script, self)
        self.al = None

    def write(self, seg, off, data):
        buf = self.r[next(n for n, at in self.o.REGIONS.items() if at == seg)]
        buf[off:off + len(data)] = data

    def word(self, at):
        return self.ds[at] | self.ds[at + 1] << 8

    def put(self, at, value):
        self.ds[at:at + 2] = (value & 0xFFFF).to_bytes(2, 'little')

    def store(self, at, text):
        self.ds[at:at + 1 + len(text)] = bytes([len(text)]) + text

    def halt(self):
        self.env.record('halt', 0)
        raise self.o.Halt


def message_text(w, name, code):
    """`0E82(name, code)`: the text of a DOS error; none for the codes 0 and 1"""
    if code in (0, 1):
        return None
    if code == 2:
        return name + w.cs(0x0D87)                      # `066F` cuts it itself
    if code in FIXED:
        return w.cs(FIXED[code])
    return w.cs(0x0E77) + str(code).encode()


def error_0e82(w, name, code):
    text = message_text(w, name, code)
    if text is not None:
        w.env.record('066F', text.hex())


def open_10a4(w, name, mode):
    """`10A4(name, mode)`: the file opened by DOS; on an error the message, and while the drive is not ready the question to try again"""
    name = name[:80]
    loud = w.ds[0xA3F1]
    if loud:
        w.env.record('05C8', (w.cs(0x1077) + name)[:80].hex(), w.ds[0xA334])
    path = name.split(b'\0')[0]
    w.store(0xDF08, name)
    while True:
        ax, flags = w.env.take('open', (5, 0))
        w.env.record('int21', mode, 0, path.hex())
        if flags & 1:
            w.put(0xDF04, 0)
            w.put(0xDF02, ax)
        else:
            w.put(0xDF02, 0)
            w.put(0xDF04, ax)
        if not loud:
            return
        if w.word(0xDF02) != 0x98:
            error_0e82(w, w.ds[0xDF09:0xDF09 + w.ds[0xDF08]], w.word(0xDF02))
            return
        question = w.cs(0x1080)
        w.env.record('0784', question.hex())
        if not w.env.take('retry', 0) & 0xFF:
            return


def open_1341(w, name):
    """`1341(name)`: open for reading and writing; whether it opened"""
    open_10a4(w, name, 0x3D02)
    w.al = int(not w.word(0xDF02))


def screen_setup_12c0(w):
    """`12C0`: the two screen pointers, the save buffer of 4000 bytes, the font and the palette"""
    w.ds[0xDD58:0xDD5C] = w.ds[0xDE1E:0xDE22]
    w.ds[0xDD5C:0xDD60] = w.ds[0xDE22:0xDE26]
    avail = w.env.take('maxavail', None)
    w.env.record('maxavail')
    avail = int.from_bytes(avail.to_bytes(4, 'little'), 'little', signed=True)
    if 0x0FA0 > avail:
        w.env.record('066F', w.cs(0x1477).hex())
        w.halt()
    pointer = w.env.take('getmem', None)
    w.env.record('getmem', 0x0FA0)
    w.ds[0xDD60:0xDD64] = pointer.to_bytes(4, 'little')
    w.write(pointer >> 16, pointer & 0xFFFF, bytes(0x0FA0))
    font = w.cs(0, 0x232A)
    ok, data = w.env.take('file', (0, b''))
    w.env.record('1284', font.hex(), 0x1000)
    if ok:
        w.env.record('int10', 0x1100, 0x1000, 0x100, data[:0x40].hex())
    palette = w.cs(0x0056, 0x232A)
    ok, data = w.env.take('file', (0, b''))
    w.env.record('1284', palette.hex(), 0x300)
    if ok:
        w.env.record('int10', 0x1012, 0, 0x10, data[3:0x43].hex())
