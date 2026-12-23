"""T599: plain readings of the season list `1B55:05D8` and the opening question `1B55:0CF2`."""

import struct

SS_SEG, DS_SEG = 0x9000, 0x2864


class World:
    """the data and stack segments and the regions, writable, with the environment of the stubbed units"""

    def __init__(self, oracle, ds, ss, regions, script, cs):
        self.o, self.cs = oracle, cs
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

    def text(self, off, seg=DS_SEG):
        return self.read(seg, off + 1, self.byte(off, seg))

    def pointed(self, at):
        return self.word(at + 2), self.word(at)

    def call(self, seg, off, *args):
        return self.env.call((seg, off), list(args))

    def move_screen(self):
        self.write(*self.pointed(0xDD58), self.read(*self.pointed(0xDD5C), 0xFA0))


def data_files_0541(w, frame):
    """`0541` with `04BB`: every `*.DAT` file that opens is counted, with its league byte and year word, at most forty"""
    w.call(0x26B8, 0x0000, b'*.DAT', 0x20, (SS_SEG, frame - 0x42))
    while not w.word(0xF924) and w.word(frame - 2, SS_SEG) < 0x28:
        if w.call(0x232A, 0x1250, w.text(frame - 0x24, SS_SEG)):
            count = w.word(frame - 2, SS_SEG) + 1
            w.write(SS_SEG, frame - 2, struct.pack('<H', count))
            w.call(0x232A, 0x1208, (SS_SEG, frame + count - 0x6B), 1)
            w.call(0x232A, 0x1208, (SS_SEG, frame + 2 * count - 0xBC), 2)
        w.call(0x24BC, 0x1054)
        w.call(0x26B8, 0x003E, (SS_SEG, frame - 0x42))


def chosen_050b(w, frame):
    """`050B`: the league byte and year of the chosen line to `DS:DCD8` and `DCDA`"""
    i = (w.byte(0x0EAA) + w.word(0x0EAC) - 1) & 0xFFFF
    w.write(DS_SEG, 0xDCDA, w.read(SS_SEG, frame - 0xBC + 2 * i, 2))
    w.write(DS_SEG, 0xDCD8, w.read(SS_SEG, frame - 0x6B + i, 1))


def season_of(w, year):
    """the season's text: the year before, a slash and the year's two digits"""
    short = str(year % 100).encode()
    return str((year - 1) & 0xFFFF).encode() + w.cs(0x05D6) + (b'0' + short)[-2:]


def season_list_05d8(w, frame):
    """`05D8`: find the data files; none ends the program, one is taken, more are chosen from the list"""
    w.call(0x232A, 0x0555, 0x19, w.cs(0x059F), (DS_SEG, 0xDD58))
    w.write(SS_SEG, frame - 2, b'\0\0')
    data_files_0541(w, frame)
    count = w.word(frame - 2, SS_SEG)
    if count == 1:
        chosen_050b(w, frame)
        return
    if not count:
        w.call(0x24BC, 0x0702, w.cs(0x05BB))
        w.env.call((0x26C9, 0x0116), [], 0)
    while True:
        w.call(0x232A, 0x052F, (DS_SEG, 0x8238), (DS_SEG, 0xDD5C))
        top = w.word(0x0EAC)
        for row, i in enumerate(range(top, top + 9), 0x0F):
            if i > count:
                break
            league = w.byte(frame - 0x6B + i, SS_SEG)
            year = w.word(frame - 0xBC + 2 * i, SS_SEG)
            w.call(0x232A, 0x041B, 0x1F, w.text(0x9A2C + 16 * league), row, 0x1C, (DS_SEG, 0xDD5C))
            w.call(0x232A, 0x041B, 0x17, season_of(w, year), row, 0x25, (DS_SEG, 0xDD5C))
        w.call(0x232A, 0x0203, w.byte(0x0EAA) + 0x0E, 0x1B, 0x12)
        w.move_screen()
        w.call(0x232A, 0x099B)
        w.call(0x232A, 0x0FD7, (DS_SEG, 0x0EAA), (DS_SEG, 0x0EAC), 9, count)
        if w.byte(0xDE88) == 2:
            chosen_050b(w, frame)
            return


def opening_0cf2(w):
    """`0CF2`: show the title and ask whether to load a saved game; answers 1 for a load"""
    w.call(0x232A, 0x052F, (DS_SEG, 0x6AE8), (DS_SEG, 0xDD5C))
    w.move_screen()
    load = w.call(0x232A, 0x06E5, w.cs(0x0C99)) & 0xFF
    if not load:
        w.call(0x1B55, 0x0AE5)
        w.call(0x1B55, 0x0730, 1)
    else:
        while not w.call(0x1B55, 0x0C3A, 1, 1) & 0xFF:          # the list, then a read of the file chosen
            if not w.call(0x232A, 0x1194, 1) & 0xFF:
                break
        w.call(0x1B55, 0x0730, 0)
        while not w.call(0x1B55, 0x0C3A, 1, 0) & 0xFF:          # the same file again, now with its league loaded
            if not w.call(0x232A, 0x1194, 1) & 0xFF:
                break
    if not load:
        w.call(0x1B55, 0x0BA1)
    w.al = load
