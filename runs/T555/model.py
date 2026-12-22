"""T555: plain readings of `0AB9:95B3`, `966F`, `01EF:23B9`, `0D49`, `3EE3` and `4743` with what they call."""

PANEL_176C, PANEL_145E = 0x176C, 0x145E


class World:
    """The data segment and the regions its pointers name (see the oracle), writable; the calls to the screens recorded."""

    def __init__(self, ds, regions, pointers, decode):
        self.ds = bytearray(ds)
        self.r = {name: bytearray(data) for name, data in regions.items()}
        self.at = pointers                   # variable offset -> (region, offset)
        self.decode = decode                 # decode(world, screen data offset): the stored screen into the buffer [DS:DD5C]
        self.calls = []

    def word(self, buf, at):
        return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8

    def put(self, buf, at, value):
        buf[at & 0xFFFF] = value & 0xFF
        buf[(at + 1) & 0xFFFF] = (value >> 8) & 0xFF

    def ptr(self, variable):
        region, offset = self.at[variable]
        return self.r[region], offset

    def club(self, number):
        buf, base = self.ptr(0xD7C2)
        return buf, (base + 62 * (number - 1)) & 0xFFFF


def human(w, club):
    """`1B55:0E7A`: is the club one of the two managers'"""
    return club in (w.ds[0xDCBA], w.ds[0xDCBB])


def take_key(w):
    """`232A:099B` with the queue of `24BC:0C17` (no key CDh in these cases)"""
    ds = w.ds
    if not w.word(ds, 0xDE8E):
        raise RuntimeError('no key left')
    key = w.word(ds, 0xDE90)
    ds[0xDE90:0xDE90 + 0x12] = ds[0xDE92:0xDE92 + 0x12]
    w.put(ds, 0xDE8E, w.word(ds, 0xDE8E) - 1)
    w.put(ds, 0xDE88, key)
    w.put(ds, 0xDE8A, key)


def menu_key(w):
    """`06E8:0000`: a key, with 2 and 0Ch read as 6 and 0Bh, 0Eh, 0Fh as 5"""
    take_key(w)
    key = w.ds[0xDE88]
    if key in (2, 0x0C):
        w.ds[0xDE88] = 6
    elif key == 0x0B or 0x0E <= key <= 0x0F:
        w.ds[0xDE88] = 5


def step(w, value, top):
    """`232A:0EC4` on a byte: 5, 7 and 6, 8 go round 1 .. top; 9, 0Bh set 1; 0Ah, 0Ch set top"""
    key = w.word(w.ds, 0xDE88)
    if key in (5, 7):
        return (value - 1 if value - 1 >= 1 else value - 1 + top) & 0xFF
    if key in (6, 8):
        return (value + 1 if value + 1 <= top else value + 1 - top) & 0xFF
    if key in (9, 0x0B):
        return 1
    if key in (0x0A, 0x0C):
        return top
    return value


def copy_screen(w):
    """4000 bytes from the buffer [DS:DD5C] to [DS:DD58] (`26C9:0A12`)"""
    source, a = w.ptr(0xDD5C)
    target, b = w.ptr(0xDD58)
    block = bytes(source[(a + i) & 0xFFFF] for i in range(4000))
    for i, byte in enumerate(block):
        target[(b + i) & 0xFFFF] = byte


def message(w, text, flag):
    """`232A:0098`: the message box when the flag is set; the flag comes back"""
    if flag:
        w.calls.append(['0702', text[:80].hex()])
    return flag


def draw_95b3(w, value):
    """`0AB9:95B3`: one of two panels by the byte DS:9A2A"""
    w.calls.append(['478C' if w.ds[0x9A2A] else '8D6F', value])


def tactics_966f(w, club):
    """`0AB9:966F(club)`: the eight tactics, bits of the club's byte +39h, until the key 1"""
    buf, rec = w.club(club)
    w.decode(w, PANEL_176C)
    w.decode(w, PANEL_145E)
    while True:
        w.calls.append(['3323', club])
        screen, base = w.ptr(0xDD5C)
        at = (base + 160 * (w.ds[0x0BEE] + 0x0F) + 2 * 0x16 - 162) & 0xFFFF
        for i in range(0x21):
            screen[(at + 2 * i + 1) & 0xFFFF] = 0x70
        copy_screen(w)
        take_key(w)
        w.ds[0x0BEE] = step(w, w.ds[0x0BEE], 8)
        if w.ds[0xDE88] == 2:
            buf[(rec + 0x39) & 0xFFFF] ^= (1 << ((w.ds[0x0BEE] - 1) & 31)) & 0xFF
        if w.ds[0x0D91] and w.ds[0x0BEE] == 8:
            w.calls.append(['10B9'])
        if w.ds[0xDE88] == 1:
            return


def swap(a, x, b, y, count):
    """`24BC:0203`: count bytes exchanged"""
    for i in range(count):
        a[(x + i) & 0xFFFF], b[(y + i) & 0xFFFF] = b[(y + i) & 0xFFFF], a[(x + i) & 0xFFFF]


def better_second_23b9(w, club):
    """`01EF:23B9(club)`: a computer club puts the better rated of its staff words +28h, +2Ah first"""
    buf, rec = w.club(club)
    if human(w, club):
        return
    first, second = w.word(buf, rec + 0x28), w.word(buf, rec + 0x2A)
    if not first or not second:
        return
    staff, s0 = w.ptr(0xDCC8)
    if staff[(s0 + 4 * second + 2) & 0xFFFF] <= staff[(s0 + 4 * first + 2) & 0xFFFF]:
        return
    for variable, size in ((0xDCD4, 1), (0xDCCC, 11), (0xDCC8, 4), (0xDCD0, 1)):
        region, base = w.ptr(variable)
        swap(region, base + size * second, region, base + size * first, size)
    staff[(s0 + 4 * first + 3) & 0xFFFF] = 0
    staff[(s0 + 4 * second + 3) & 0xFFFF] = 1


def free_slot(buf, at):
    """`1B55:5CA9`: the number (from 1) of the first of 20 words that is 0, or 0"""
    for i in range(1, 21):
        if not (buf[(at + 2 * i - 2) & 0xFFFF] or buf[(at + 2 * i - 1) & 0xFFFF]):
            return i
    return 0


def both_full_5cfb(w, manager):
    """`1B55:5CFB(manager)`: his club's 20 slots and his list of 20 are both full: message and 1"""
    club = w.ds[0xDCB9 + manager]
    squad, rec = w.club(club)
    game, g = w.ptr(0xD7D2)
    if free_slot(squad, rec) or free_slot(game, g + 0x28 * manager + 0x30):
        return 0
    w.calls.append(['0702', pascal_of(w, 0x1B55, 0x5CE5).hex()])
    return 1


def wage_limit_5dc7(w, manager):
    """`1B55:5DC7(manager)`: the adults with a contract left in the squad and in the list, against (rating - 1) / 16 + 22 where the
    rating is that of the staff member in the club's word +30h"""
    club = w.ds[0xDCB9 + manager]
    squad, rec = w.club(club)
    game, g = w.ptr(0xD7D2)
    players, p = w.ptr(0xD7BA)
    contracts, c = w.ptr(0xD7BE)
    count = 0
    for buf, at in ((squad, rec), (game, g + 0x28 * manager + 0x30)):
        for i in range(20):
            pid = w.word(buf, at + 2 * i)
            if pid and players[(p + 8 * pid + 1) & 0xFFFF] > 0x11 and contracts[(c + 15 * pid + 0x0C) & 0xFFFF] > 0:
                count += 1
    staff, s0 = w.ptr(0xDCC8)
    rating = staff[(s0 + 4 * w.word(squad, rec + 0x30) + 2) & 0xFFFF]
    below = (rating - 1) // 16 if rating else 0
    return int(count >= below + 22)


def short_of_players_06a2(w, pid):
    """`01EF:06A2(id)`: the player's club is a computer's with fewer players than its level's size"""
    players, p = w.ptr(0xD7BA)
    club = players[(p + 8 * pid) & 0xFFFF]
    if human(w, club):
        return 0
    buf, rec = w.club(club)
    level = buf[(rec + 0x37) & 0xFFFF]
    size = w.ds[(0xA262 + level - (256 if level >= 0x80 else 0)) & 0xFFFF]
    return int(buf[(rec + 0x32) & 0xFFFF] < size)


def name_44dc(w, pid):
    """`1B55:44DC(id)`: the name, at most 10 characters"""
    index, i = w.ptr(0xD7A6)
    text, t = w.ptr(0xD7A2)
    start, end = w.word(index, i + 2 * pid), w.word(index, i + 2 * pid + 2)
    n = (end - start) & 0xFFFF
    return bytes(text[(t + start + k) & 0xFFFF] for k in range(min(n & 0xFF, 10)))


def pascal_of(w, segment, offset):
    """a string of the code image (filled in by the harness)"""
    return w.texts[(segment, offset)]


def gates_0d49(w, pid):
    """`01EF:0D49(id)`: three gates, then the bid screen"""
    game, g = w.ptr(0xD7D2)
    manager = game[(g + 4) & 0xFFFF]
    if both_full_5cfb(w, manager):
        return
    if message(w, pascal_of(w, 0x01EF, 0x0D02), wage_limit_5dc7(w, manager)):
        return
    flag = short_of_players_06a2(w, pid)
    if message(w, (name_44dc(w, pid) + pascal_of(w, 0x01EF, 0x0D2F))[:255], flag):
        return
    w.calls.append(['0B1F', pid])


def division(w):
    """the level of the current manager's club plus 1, or 1 if he has none"""
    game, g = w.ptr(0xD7D2)
    manager = game[(g + 4) & 0xFFFF]
    club = w.ds[0xDCB9 + manager]
    if not club:
        return 1
    buf, rec = w.club(club)
    return (buf[(rec + 0x37) & 0xFFFF] + 1) & 0xFF


def results_3ee3(w, week, flag):
    """`01EF:3EE3(week, flag)`: a league's results, the division stepped with the keys"""
    if message(w, pascal_of(w, 0x01EF, 0x3ECA), int(w.ds[(0xA26A + week) & 0xFFFF] != 0)):
        return
    w.calls.append(['791E', week])
    chosen = division(w)
    w.decode(w, 0x4EDA if flag & 0xFF else 0x6C12)
    while True:
        w.calls.append(['3DD9', week, w.ds[(0x02B5 + chosen) & 0xFFFF]])
        copy_screen(w)
        menu_key(w)
        chosen = step(w, chosen, 5)
        if w.ds[0xDE88] == 1 or (flag & 0xFF and w.ds[0xDE88] != 0x0D):
            return


def tables_4743(w, flag):
    """`01EF:4743(flag)`: the league tables, one division after another"""
    chosen = division(w)
    w.decode(w, 0x6C6C if flag & 0xFF else 0x4EDA)
    while True:
        w.calls.append(['467A', ((((chosen - 1) << 4) + 1) & 0xFFFF)])
        menu_key(w)
        if w.ds[0xDE88] != 0x0D and not flag & 0xFF:
            w.ds[0xDE88] = 1
        else:
            chosen = step(w, chosen, 5)
        if w.ds[0xDE88] == 1:
            return
