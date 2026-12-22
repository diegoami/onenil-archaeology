"""T560: the rules of six routines (a model, checked against the routines' machine code): the manager's name prompt (`0006:0002`), the viewer of a past season (`0006:14E2`), the history page's round name
(`0006:16B7`), its club field (`0006:175A`) and the page (`0006:17DC`), and the load of a game file by name (`1B55:7A5D`).

`rule(name, args, state, script)` -> (the calls, the state after); `args` are the words in the order pushed, `state` {'ds': bytes, 'ss': bytes, 'regions': {name: bytes}, 'segments': {name: segment}}, `script` {stub: [answers]}."""

DS, SS = 0x2864, 0x9000


def signed8(v):
    return v - 0x100 if v & 0x80 else v


class Machine:
    def __init__(self, state, script):
        self.ds = bytearray(state['ds'])
        self.ss = bytearray(state['ss'])
        self.regions = {key: bytearray(v) for key, v in state['regions'].items()}
        self.mem = {state['segments'][key]: v for key, v in self.regions.items()}
        self.mem[DS] = self.ds
        self.mem[SS] = self.ss
        self.script = {key: list(v) for key, v in script.items()}
        self.calls = []

    def byte(self, seg, off):
        return self.mem[seg][off & 0xFFFF]

    def word(self, seg, off):
        return self.byte(seg, off) | self.byte(seg, off + 1) << 8

    def put(self, seg, off, value):
        self.mem[seg][off & 0xFFFF] = value & 0xFF

    def put_bytes(self, seg, off, data):
        for i, b in enumerate(data):
            self.put(seg, off + i, b)

    def get_bytes(self, seg, off, n):
        return bytes(self.byte(seg, off + i) for i in range(n))

    def far(self, at):
        return self.word(DS, at + 2), self.word(DS, at)

    def text(self, seg, off):
        """The characters of the Pascal string at seg:off."""
        return self.get_bytes(seg, off + 1, self.byte(seg, off))

    def pascal(self, seg, off):
        t = self.text(seg, off)
        return bytes([len(t)]) + t

    def assign(self, seg, off, text, most):
        """`26C9:0B6D`: the string, cut to `most`."""
        t = text[:most]
        self.put_bytes(seg, off, bytes([len(t)]) + t)

    def call(self, name, *words):
        self.calls.append((name, *words))
        if len(self.calls) // len(self.ds):            # a runaway loop
            raise OverflowError('too many calls')

    def answer(self, name, default):
        queue = self.script.get(name)
        return queue.pop(0) if queue else default

    # ---- the printers (they leave their colour in DS:DD64)

    def colour_word(self, value):
        self.put(DS, 0xDD64, value)
        self.put(DS, 0xDD65, value >> 8)

    def paint(self, name, colour, text, row, column):
        self.colour_word(colour & 0xFF)
        self.call(name, colour & 0xFF, bytes([len(text)]) + text, row & 0xFF, column & 0xFF, DS, 0xDD5C)

    def write(self, text, row, column):
        self.call('232A:039D', self.word(DS, 0xDD64), bytes([len(text)]) + text, row & 0xFF, column & 0xFF, DS, 0xDD5C)


def upcase(c):
    return c - 0x20 if 0x61 <= c <= 0x7A else c


# ---------------------------------------------------------------- 0006:0002: the manager's name

def manager_name(m, args):
    manager, row, column, source_seg, source_off, nation = args
    source = m.text(source_seg, source_off)
    pool_seg, pool_off = m.far(0xDCCC)
    ini_seg, ini_off = m.far(0xDCD4)
    entry = pool_off + 11 * manager
    default = bytes([m.byte(ini_seg, ini_off + manager)]) + b' ' + m.text(pool_seg, entry)
    buf = bytearray()          # the prompt's buffer (the default holds at least the initial and the blank, so nothing older is read)

    def assign_buf(t):
        t = t[:12]
        buf[:1 + len(t)] = bytes([len(t)]) + t

    assign_buf(default)
    if row == 0:
        assign_buf(source)
    else:
        m.call('232A:0C5C', bytes(buf), 12, column & 0xFF, (column + 12) & 0xFFFF, row & 0xFF)
        typed = m.answer('232A:0C5C', None)
        if typed is not None:
            buf[:len(typed)] = typed
    m.put(ini_seg, ini_off + manager, buf[1])
    rest = bytes(buf[1:1 + buf[0]])[1 + (buf[2] == 0x20):]
    m.put(pool_seg, entry + 1, upcase(m.byte(pool_seg, entry + 1)))
    m.assign(pool_seg, entry, rest, 10)
    if nation & 0xFF != 0:
        nat_seg, nat_off = m.far(0xDCD0)
        m.put(nat_seg, nat_off + manager, nation)


# ---------------------------------------------------------------- 0006:14E2: the viewer

def byte4(m):
    seg, off = m.far(0xD7D2)
    return seg, off + 4


def load_by_name(m, name):
    m.call('1B55:7A5D', bytes([len(name)]) + name, m.byte(DS, 0x8606))
    loaded = m.answer('1B55:7A5D', None)
    if loaded is not None:
        m.put(*byte4(m), loaded)


def viewer(m, args):
    seg, off = args
    name = m.text(seg, off)[:12]
    m.call('232A:1250', bytes([len(name)]) + name)
    if m.answer('232A:1250', None) == 0:
        message = b'Cannot find seasonal info for this year...'
        m.call('24BC:0702', bytes([len(message)]) + message)
        return
    m.call('1B55:0DE2')
    human = m.byte(*byte4(m))
    load_by_name(m, name)
    m.put(*byte4(m), human)
    m.put(DS, 0x8606, 1)
    leave = False
    while not leave:
        m.call('232A:052F', DS, 0x4C6E, DS, 0xDD5C)
        m.call('232A:052F', DS, 0x4342, DS, 0xDD5C)
        m.call('1B55:795A')
        title = m.answer('1B55:795A', None) or b''
        m.paint('232A:041B', 0xB, title, 2, 0x47)
        m.call('232A:0203', m.byte(DS, 0x29 + m.byte(DS, 0x28)), 0x3B, 0x14)
        m.call('0006:1197')
        m.call('232A:0507', 0, 1, 0x13, 0x0B, 0x17, DS, 0xDD5C)
        club = m.byte(DS, 0xDCB9 + m.byte(*byte4(m)))
        if club == 0:
            m.call('0006:144B')
        else:
            m.call('1B55:345A', club, 1)
        m.call('232A:052F', DS, 0x6322, DS, 0xDD5C)
        m.call('232A:052F', DS, 0x4C4A, DS, 0xDD5C)
        m.call('232A:0F8B', DS, 0x28, 7, m.byte(DS, 0x8606))
        row, key = m.answer('232A:0F8B', (m.byte(DS, 0x28), 1))
        m.put(DS, 0x28, row)
        m.put(DS, 0xDE88, key)
        m.put(DS, 0xDE89, 0)
        key = m.byte(DS, 0xDE88)
        if key == 1:
            leave = True
        elif key == 0xD:
            m.call('1B55:3108')
        elif key == 2:
            if row == 1:
                m.call('01EF:4743', 1)
            elif row == 2:
                m.call('01EF:48DB')
            elif row == 3:
                m.call('0006:07A1', 2)
            elif row == 4:
                m.call('01EF:1D7A')
            elif row == 5:
                m.call('0006:0F7B')
            elif row == 6:
                m.call('0006:07A1', 5)
            elif row == 7:
                leave = True
    m.put(DS, 0xDE88, 0)
    m.put(DS, 0xDE8A, 0)
    m.call('24BC:1054')
    load_by_name(m, m.text(DS, 0xD731))
    m.call('24BC:1054')
    m.put(DS, 0x8606, 0)


# ---------------------------------------------------------------- 0006:16B7, 175A, 17DC: the history page

def record(m, parent):
    """The record under the cursor (the byte below the grandparent's frame pointer): 0x3B bytes, the first is number 1."""
    seg, off = m.far(0xDCBC)
    return seg, (off + 0x3B * m.byte(SS, parent - 1) - 0x3B) & 0xFFFF


def round_name(m, args):
    """16B7: the characters (at most 15) of the round's string."""
    value, kind, parent = args
    seg, rec = record(m, parent)
    k = kind & 0xFF
    if 3 <= k <= 4:
        index = value + 2
    elif k == 6:
        index = m.byte(DS, value + 0xC7)
    else:
        index = m.byte(DS, value + 0xBD)
    index &= 0xFFFF
    if index == 8:
        human = m.byte(*byte4(m))
        if m.byte(seg, rec + 2 * signed8(k) - 5) == m.byte(seg, rec + 9 * human + 0x22):
            index = 10
    return m.text(DS, 0x24 + 14 * index)[:15]


def club_field(m, args):
    """175A: the field of a club's name: the player's own in white."""
    club, colour, row, column, parent = args
    seg, rec = record(m, parent)
    m.call('1B55:0EE3', 0, row, column)
    human = m.byte(*byte4(m))
    m.colour_word(0xF if m.byte(seg, rec + 9 * human + 0x22) == club else colour)
    names_seg, names_off = m.far(0xD7B2)
    m.write(m.text(names_seg, names_off + 16 * club - 16), row, column)


def page(m, parent):
    seg, rec = record(m, parent)
    last = m.word(seg, rec + 0x27)
    year = str((last - 3) & 0xFFFF) + '/' + '%02d' % (((last - 2) & 0xFFFF) % 100)
    m.paint('232A:041B', 0xE, year.encode(), 1, 0x4A)
    for kind in (3, 4, 6, 7, 8):
        for j in (0, 1):
            club_field(m, (m.byte(seg, rec + 2 * kind + j - 6), m.byte(seg, rec + 2 * kind + j + 6), m.byte(DS, 0xD1 + kind), m.byte(DS, 0xDA + j), parent))
    for level in range(5):
        colour = m.byte(DS, 0xA23C + level)
        m.paint('232A:041B', colour, m.text(DS, 0xDCE6 + 16 * level), 0x11 + level, 5)
        for place in (1, 2, 3):
            club_field(m, (m.byte(seg, rec + 3 * level + place + 0x17), colour, 0x11 + level, m.byte(DS, 0xDB + place), parent))
    own = (rec + 9 * m.byte(*byte4(m)) + 0x20) & 0xFFFF
    if m.byte(seg, own + 2) == 0:
        return
    club_field(m, (m.byte(seg, own + 2), None, 4, 0x3B, parent))          # (the own club: white whatever the colour passed)
    level = signed8(m.byte(seg, own))
    colour = m.byte(DS, 0xA23C + level)
    m.paint('232A:030C', colour, str(m.byte(seg, own + 1)).encode(), m.byte(seg, own) + 0x11, 0x4C)
    for kind in range(3, 9):
        value = m.byte(seg, own + kind)
        if value != 0 and kind != 5:
            m.write(round_name(m, (value, kind, parent)), m.byte(DS, 0xD1 + kind), 0x3B)


# ---------------------------------------------------------------- 1B55:7A5D: the load of a game file by name

def load_game(m, args):
    seg, off = args
    name = m.text(seg, off)[:12]
    directory_and_name = m.text(DS, 0xD73E)[:0x50]
    paths = m.get_bytes(DS, 0xD6EC, 0x52)
    m.put_bytes(DS, 0xD731, bytes([len(name)]) + name)
    m.assign(DS, 0xD73E, m.text(DS, 0xD6EC) + m.text(DS, 0xD731), 0x50)
    loading = True
    while loading:
        m.call('1B55:0C3A', 1, 0, m.pascal(DS, 0xD73E), m.pascal(DS, 0xD731))
        loading = False
        answer = m.answer('1B55:0C3A', None)          # None: the file loads and nothing else changes
        if answer is not None:
            ok, bytes_ = answer
            for at, v in bytes_.items():
                m.put(DS, at, v)
            if ok == 0:
                m.call('232A:1194', 0)
                loading = m.answer('232A:1194', 0) != 0
    m.put_bytes(DS, 0xD73E, bytes([len(directory_and_name)]) + directory_and_name)          # (the path and the record do not overlap: either order)
    m.put_bytes(DS, 0xD6EC, paths)


def rule(name, args, state, script):
    m = Machine(state, script)
    if name == '0002':
        manager_name(m, args)
    elif name == '14E2':
        viewer(m, args)
    elif name == '16B7':
        text = round_name(m, (args[2], args[3], args[4]))
        m.put_bytes(args[0], args[1], bytes([len(text)]) + text)
    elif name == '175A':
        club_field(m, args)
    elif name == '17DC':
        page(m, args[0])
    else:
        load_game(m, args)
    return m.calls, {'ds': m.ds, 'ss': m.ss, 'regions': m.regions}

