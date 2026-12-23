"""T583: plain readings of the save, load and start routines of segment 1B55."""

SS_SEG, DS_SEG = 0x9000, 0x2864


class World:
    """the data and stack segments and the regions, writable, with the environment of the stubbed units"""

    def __init__(self, oracle, ds, ss, regions, script):
        self.o = oracle
        self.m = {DS_SEG: bytearray(ds), SS_SEG: bytearray(ss)}
        for name, seg in oracle.REGIONS.items():
            self.m[seg] = bytearray(regions[name])
        self.env = oracle.Env(script, self)
        self.al = None

    def write(self, seg, off, data):
        buf = self.m[seg]
        for i, b in enumerate(data):
            buf[(off + i) & 0xFFFF] = b

    def read(self, seg, off, n):
        buf = self.m[seg]
        return bytes(buf[(off + i) & 0xFFFF] for i in range(n))

    def byte(self, off, seg=DS_SEG):
        return self.m[seg][off & 0xFFFF]

    def word(self, off, seg=DS_SEG):
        return int.from_bytes(self.read(seg, off, 2), 'little')

    def put(self, off, value, seg=DS_SEG, size=1):
        self.write(seg, off, (value & (256 ** size - 1)).to_bytes(size, 'little'))

    def text(self, off, seg=DS_SEG):
        return self.read(seg, off + 1, self.byte(off, seg))

    def store(self, off, text, size, seg=DS_SEG):
        text = text[:size]
        self.write(seg, off, bytes([len(text)]) + text)

    def call(self, seg, off, *args):
        return self.env.call((seg, off), list(args))

    def halt(self):
        self.env.call((0x26C9, 0x0116), [], 0)


def season_00c1(w, year, dest):
    """`00C1(year, dest)`: the two digits of the year"""
    text = str(year % 100).encode()
    if len(text) == 1:
        text = b'0' + text
    w.write(dest[0], dest[1], bytes([len(text)]) + text)          # `0B6D` cuts to 10; two digits are never longer


def name_of(frame, i):
    """the 13-byte name entry of the frame"""
    return (frame - 0x257 + 13 * i) & 0xFFFF


def stem_0258(w, frame):
    """`0258(frame)`: count the found file and keep its name up to the first dot, at most 12 characters"""
    count = (w.word(frame - 2, SS_SEG) + 1) & 0xFFFF
    w.put(frame - 2, count, SS_SEG, 2)
    name = w.text(frame - 0x24, SS_SEG)
    stem, dot, _ = name.partition(b'.')
    w.store(name_of(frame, count), stem if dot else b'', 12, SS_SEG)


def search(w, frame, pattern, each):
    """`02A9` and `0541`: find first, then find next while DOS reports no error and fewer than 40 are counted"""
    w.call(0x26B8, 0x0000, pattern[:12], 0x20, (SS_SEG, (frame - 0x42) & 0xFFFF))
    while not w.word(0xF924) and w.word(frame - 2, SS_SEG) < 0x28:
        each(w, frame)
        w.call(0x26B8, 0x003E, (SS_SEG, (frame - 0x42) & 0xFFFF))


def data_file_04bb(w, frame):
    """`04BB(frame)`: if the found file opens, read its league byte and year word into the frame's arrays; close"""
    if w.call(0x232A, 0x1250, w.text(frame - 0x24, SS_SEG)):
        count = (w.word(frame - 2, SS_SEG) + 1) & 0xFFFF
        w.put(frame - 2, count, SS_SEG, 2)
        w.call(0x232A, 0x1208, (SS_SEG, (frame + count - 0x6B) & 0xFFFF), 1)
        w.call(0x232A, 0x1208, (SS_SEG, (frame + 2 * count - 0xBC) & 0xFFFF), 2)
    w.call(0x24BC, 0x1054)


def chosen_050b(w, frame):
    """`050B(frame)`: the league and year of the chosen line"""
    i = (w.byte(0x0EAA) + w.word(0x0EAC) - 1) & 0xFFFF
    w.put(0xDCDA, w.word(frame - 0xBC + 2 * i, SS_SEG), size=2)
    w.put(0xDCD8, w.byte(frame - 0x6B + i, SS_SEG))


def data_files_0541(w, pattern, frame):
    search(w, frame, pattern, data_file_04bb)


def block_08d9(w, pointer, size, frame):
    """`08D9`: read, or write while no write has failed"""
    if w.byte(frame + 4, SS_SEG):
        w.call(0x232A, 0x1208, pointer, size)
    elif w.byte(frame - 2, SS_SEG):
        w.put(frame - 2, w.call(0x232A, 0x11E3, pointer, size), SS_SEG)


# the blocks of the saved game after the league byte and the year: a pointer variable or a data address, and the size
BLOCKS = [(0xD7BA, 0x7A88, True), (0xD7BE, 0xE5BF, True), (0xD7C2, 0x2AA0, True), (0xD7C6, 0x840, True), (0xD7CA, 0x77A0, True),
          (0xD7CE, 0x27E0, True), (0xD7D2, 0xF7, True), (0xD7D6, 0xB0, False), (0xDCA6, 8, False), (0xDCAE, 8, False), (0xDCB6, 0x60, True),
          (0xDCBA, 2, False), (0xDE84, 2, True), (0xDCBC, 0x6EA, True), (0xDCC0, 0x1FA0, True), (0xDCC4, 0xBC, True), (0xDCC8, 0xFA4, True),
          (0xDCD4, 0x3E9, True), (0xDCCC, 0x2B03, True), (0xDCD0, 0x3E9, True), (0xD7AA, 0xF51, True), (0xD936, 0xB0, False),
          (0xD9E6, 0xB0, False), (0xDCDC, 0x1D0, True), (0xDCE0, 1, False), (0xDCE2, 0x4674, True)]


def pointed(w, at, through):
    return (w.word(at + 2), w.word(at)) if through else (DS_SEG, at)


def transfer_091d(w, read):
    """`091D(read)`: the whole saved game, block by block; a load stops after the league and year when `DS:0EC4` asks for it"""
    signed = read - 0x100 if read >= 0x80 else read
    w.call(0x232A, 0x0555, 0x19, w.text((0x0EAE + 11 * signed) & 0xFFFF) + b'.....', (DS_SEG, 0xDD58))
    ok = 1

    def block(pointer, size):
        nonlocal ok
        if read:
            w.call(0x232A, 0x1208, pointer, size)
        elif ok:
            ok = w.call(0x232A, 0x11E3, pointer, size)

    block((DS_SEG, 0xDCD8), 1)
    block((DS_SEG, 0xDCDA), 2)
    if w.byte(0x0EC4) and read:
        w.put(0x0EC4, 0)
        w.call(0x24BC, 0x1054)
        w.al = 1
        return 1
    for at, size, through in BLOCKS:
        block(pointed(w, at, through), size)
    w.call(0x24BC, 0x1054)
    w.al = ok
    return ok


def path_030c(w, k, frame):
    """`030C(k)`: the name of line k with `.1-0`, split by the path splitter, the directory and name joined at `DS:D73E`"""
    text = w.text(name_of(frame, k), SS_SEG)
    w.call(0x24BC, 0x14EE, (text + b'.1-0')[:255], (DS_SEG, 0xD6EC))
    w.store(0xD73E, w.text(0xD6EC) + w.text(0xD731), 0x50)


def saved_games_03a5(w, frame):
    """`03A5`: find the saved games; none ends the program, one is taken, more are chosen from the box"""
    w.call(0x232A, 0x0555, 0x19, b'Looking for saved games...', (DS_SEG, 0xDD58))
    w.write(SS_SEG, frame - 2, b'\0\0')
    search(w, frame, b'*.1-0', stem_0258)
    count = w.word(frame - 2, SS_SEG)
    if count == 0:
        w.call(0x24BC, 0x0702, b'Cannot find any saved games')
        w.halt()
    if count == 1:
        path_030c(w, 1, frame)
        return
    while True:
        w.call(0x232A, 0x052F, (DS_SEG, 0x8238), (DS_SEG, 0xDD5C))
        w.call(0x232A, 0x052F, (DS_SEG, 0x4366), (DS_SEG, 0xDD5C))
        top = w.word(0x0EA8)
        row = 0x0E
        for i in range(top, top + 9):             # a first line past 0xFFF7 is past the count, at most 40, anyway
            if i > count:
                break
            row += 1
            w.call(0x232A, 0x041B, 0x1F, w.text(name_of(frame, i), SS_SEG), (i & 0xFF00) | (row & 0xFF), 0x1C, (DS_SEG, 0xDD5C))
        w.call(0x232A, 0x0203, w.byte(0x0EA6) + 0x0E, 0x1B, 0x12)
        w.write(*pointed(w, 0xDD58, True), w.read(*pointed(w, 0xDD5C, True), 0xFA0))
        w.call(0x232A, 0x099B)
        w.call(0x232A, 0x0FD7, (DS_SEG, 0x0EA6), (DS_SEG, 0x0EA8), 9, count)
        if w.byte(0xDE88) == 2:
            path_030c(w, (w.byte(0x0EA6) + w.word(0x0EA8) - 1) & 0xFFFF, frame)
            return


def ask_0ba1(w):
    """`0BA1`: the number of players, asked until `game[3]` is non-zero (F235); Return stores it, Escape ends the program"""
    game = pointed(w, 0xD7D2, True)
    while True:
        w.call(0x232A, 0x052F, (DS_SEG, 0x7B96), (DS_SEG, 0xDD5C))
        j = 1 if w.byte(0x0F04) == 2 else 0
        w.call(0x232A, 0x041B, 5, w.text(0x0F08 + 4 * j), 0x18, 0x24, (DS_SEG, 0xDD5C))
        j = 1 if w.byte(0x0F04) == 2 else 0
        w.call(0x232A, 0x0203, 0x15, w.byte(0x0F06 + j), 7)
        w.call(0x232A, 0x0F8B, (DS_SEG, 0x0F04), 2)
        code = w.byte(0xDE88)
        if code == 2:
            w.put(game[1] + 3, w.byte(0x0F04), game[0])
        elif code == 1:
            w.halt()
        if w.byte(game[1] + 3, game[0]):
            return


def open_0c3a(w, existing, read, frame):
    """`0C3A(existing, read)`: choose an existing game first if asked, open the file and run the transfer"""
    if existing:
        saved_games_03a5(w, frame)
    ok = 0
    if w.byte(0xDE8A) == 1:
        w.put(0xDF02, 0x00FF, size=2)
    elif read:
        ok = w.call(0x232A, 0x1250, w.text(0xD73E))
    else:
        ok = w.call(0x232A, 0x121C, w.text(0xD73E))
    if ok:
        ok = transfer_091d(w, read)
    w.al = ok
