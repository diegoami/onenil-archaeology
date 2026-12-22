"""T532: the rules F527 states for nine routines of segment `06E8`. Each function takes the world `w` (the memory and the callees) and the words pushed to the routine."""


def signed(value):
    value &= 0xFF
    if value > 0x7F:
        value -= 0x100
    return value


def seg_0C23(w, args):
    slot, club, parent = args
    w.set_local_word(parent - 6, w.local(parent - 6) + 1)
    w.set_ds(0xD4FB + slot, club)
    w.set_local_byte(parent - 0xB9 + club, 1)
    country = w.byte(w.far(0xD7B6), w.ds(0xD4FB + slot) - 1)
    at = parent - 0x139 + country
    w.set_local_byte(at, w.local_byte(at) + 1)


def seg_0E75(w, args):
    bp = w.bp

    def enter(slot, club):
        seg_0C23(w, (slot, club, bp))

    def seed(at):
        if w.local_byte(bp - 0xB9 + w.ds(at)) == 0:
            enter(w.local(bp - 6) + 1, w.ds(at))

    if w.byte(w.far(0xD7D2), 1) != 1:
        w.call('1B55:74AF')
    w.call('24BC:0222', *w.far(0xDCDC), 0x1D0, 0)
    w.call('24BC:0222', *w.far(0xD7CA), 0x77A0, 0)
    w.call('24BC:0222', *w.far(0xD7CE), 0x27E0, 0)
    w.call('24BC:0222', w.DS, 0xDCA6, 8, 0)
    w.call('24BC:0222', *w.far(0xDCB6), 0x60, 0)
    w.call('24BC:0222', *w.far(0xD7C6), 0x840, 0)
    for club in range(1, 0xB1):
        for week in range(1, 0x3B):
            w.set_byte(w.far(0xD7CA), 0xAE * club + 3 * week - 0xB1, w.ds(0xA26A + week))
    w.set_local_word(bp - 6, 0)
    w.call('24BC:0222', w.SS, bp - 0xB8, 0xB0, 0)
    w.call('24BC:01C2', w.DS, 0xD826, w.DS, 0xD54C, 0x60)
    for place in range(1, 5):
        enter(place, w.ds(0xD7D5 + place))
    enter(5, w.ds(0xD7E6))
    w.set_local_word(bp - 6, 5)
    w.call('06E8:0DCC', 6, 1, bp)
    w.set_local_word(bp - 6, 0)
    for at in range(0xD7DA, 0xD7DE):
        seed(at)
    w.call('06E8:0DCC', 7, 1, bp)
    w.set_local_word(bp - 6, 0)
    for at in range(0xD7DE, 0xD7E6):
        seed(at)
    seed(0xD7E7)
    w.call('06E8:0DCC', 8, 2, bp)


def seg_2207(w, args):
    block = w.far(0xDCBC)
    for at, week, base in ((0xF, 0x25, 0), (0x10, 0x25, 0), (0x11, 0x33, 2), (0x12, 0x33, 2), (9, 0x39, 6), (0xA, 0x39, 6), (0xB, 0x30, 8), (0xC, 0x30, 8)):
        club = w.byte(w.far(0xD7D2), at)
        won = w.call('1B55:1735', club, week)
        w.set_byte(block, base + signed(won), club)
    for at in (0xD, 0xE):
        club = w.byte(w.far(0xD7D2), at)
        won = w.call('1B55:1ADA', club, 0x30, 0x35)
        w.set_byte(block, 0xA + signed(won), club)
    for kind in (3, 4, 6, 7, 8):
        for side in range(2):
            club = w.byte(block, 2 * kind + side - 6)
            level = signed(w.byte(w.far(0xD7C2), 0x3E * club - 7))
            w.set_byte(block, 2 * kind + side + 6, w.ds(0xA23C + level))
    for kind in (3, 4, 6, 7, 8):
        for side in range(2):
            club = w.byte(block, 2 * kind + side - 6)
            record = w.far(0xDCC0)
            offset = 0x2E * (club - 1) + side + (5 if kind in (3, 4) else 7)
            w.set_byte(record, offset, w.byte(record, offset) + 1)


def seg_246E(w, args):
    block = w.far(0xDCBC)
    for division in range(5):
        start = w.ds(0x35A + division)
        w.call('24BC:01C2', w.DS, 0xD7D5 + start, block[0], block[1] + 0x18 + 3 * division, 3)
        club = w.byte(block, 0x18 + 3 * division)
        record = w.far(0xDCC0)
        offset = 0x2E * (club - 1) + division
        w.set_byte(record, offset, w.byte(record, offset) + 1)


def seg_24E9(w, args):
    for place in range(1, 0xB1):
        club = w.ds(0xD7D5 + place)
        rows, records = w.far(0xD7C6), w.far(0xDCC0)
        row, record = 12 * (club - 1), 0x2E * (club - 1)
        w.set_byte(records, record + 9, max(w.byte(records, record + 9), w.byte(rows, row + 1)))
        w.set_word(records, record + 10, max(w.word(records, record + 10), w.word(rows, row + 8)))


def seg_25E7(w, args):
    parent, = args
    block = w.far(0xDCBC)
    count = w.byte(w.far(0xD7D2), 3)
    for human in range(1, count + 1):
        if w.ds(0xDCB9 + human) != 0:
            entry = 0x20 + 9 * human
            w.set_byte(block, entry + 2, w.ds(0xDCB9 + human))
            w.set_byte(block, entry, w.byte(w.far(0xD7C2), 0x3E * w.ds(0xDCB9 + human) - 7))
            w.set_byte(block, entry + 1, w.byte(w.far(0xD7C2), 0x3E * w.ds(0xDCB9 + human) - 8))
            for kind in (3, 4, 6, 7, 8):
                weeks = w.call('06E8:2593', w.byte(block, entry + 2), kind, parent)
                w.set_byte(block, entry + kind, weeks)


def seg_26C3(w, args):
    bp = w.bp
    block = w.far(0xDCBC)
    w.call('24BC:01C2', block[0], block[1], block[0], block[1] + 0x3B, 0x6AF)
    w.call('24BC:0222', block[0], block[1], 0x3B, 0)
    year = w.byte(w.far(0xD7D2), 1) + w.ds_word(0xDCDA)
    w.set_word(w.far(0xDCBC), 0x27, year)
    for name in ('06E8:24E9', '06E8:2207', '06E8:246E', '06E8:25E7'):
        w.call(name, bp)
    for place in range(1, 0xB1):
        club = w.ds(0xD7D5 + place)
        clubs = w.far(0xD7C2)
        w.call('06E8:1D4F', club, clubs[0], clubs[1] + 0x3E * (club - 1))
    state = w.far(0xD7D2)
    count = w.byte(state, 3)
    for human in range(1, count + 1):
        if w.ds(0xDCB9 + human) != 0:
            manager = w.byte(state, 4)
            w.call('06E8:1D4F', w.ds(0xDCB9 + manager), state[0], state[1] + 0x30 + 0x28 * manager)


def seg_2B01(w, args):
    bp = w.bp
    w.call('06E8:1C86')
    w.call('24BC:01C2', w.DS, 0xD7D6, w.DS, 0xD4FC, 0xB0)
    w.call('06E8:2836', bp)
    w.call('06E8:2A76', bp)


def seg_32E3(w, args):
    bp = w.bp
    for place in range(1, 0xB1):
        w.set_local_byte(bp - 3, w.call('1B55:0E7A', w.ds(0xD7D5 + place)))
        if w.local_byte(bp - 3) != 0:
            manager = 1 if w.ds(0xD7D5 + place) == w.ds(0xDCBA) else 2
            w.set_byte(w.far(0xD7D2), 4, manager)
        club = w.ds(0xD7D5 + place)
        clubs = w.far(0xD7C2)
        w.call('06E8:3123', clubs[0], clubs[1] + 0x3E * (club - 1), bp)
        if w.local_byte(bp - 3) != 0:
            manager = 1 if w.ds(0xD7D5 + place) == w.ds(0xDCBA) else 2
            state = w.far(0xD7D2)
            w.call('06E8:3123', state[0], state[1] + 0x30 + 0x28 * manager, bp)


RULES = {'0C23': seg_0C23, '0E75': seg_0E75, '2207': seg_2207, '246E': seg_246E, '24E9': seg_24E9, '25E7': seg_25E7, '26C3': seg_26C3, '2B01': seg_2B01, '32E3': seg_32E3}
