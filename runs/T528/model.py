"""T528: the rules F523 states for eight routines of segment `01EF`. Each function takes the world `w` (the memory and the callees) and the words pushed to the routine."""


def seg_2142(w, args):
    bp = w.bp
    for below, size in ((0x2A, 0x2A), (0x54, 0x2A), (0x5C, 7), (0x64, 7)):
        w.call('24BC:0222', w.SS, bp - below, size, 0)
    for first, last, level in ((1, 16, 0), (17, 32, 1), (33, 48, 2), (49, 64, 3), (65, 80, 4), (81, 96, 5), (97, 176, 6)):
        w.call('01EF:1EAA', first, last, level, bp)
    state = w.far(0xD7D2)
    if w.byte(state, 1) != 1:
        w.call('01EF:1FF2', w.SS, bp - 0x2A, w.DS, 0x5E10, bp)
        w.call('01EF:1FF2', w.SS, bp - 0x54, w.DS, 0x5A8A, bp)


def seg_22CE(w, args):
    bp = w.bp
    w.call('24BC:01C2', w.DS, 0xD7D6, w.DS, 0xD4FC, 0xB0)
    w.call('01EF:21F0', 1, 0xB0, bp)
    for place in range(1, 0xB1):
        club = w.ds(0xD7D5 + place)
        clubs = w.far(0xD7C2)
        w.set_byte(clubs, 0x3E * club - 0x3E + 0x33, place)
    w.call('24BC:0203', w.DS, 0xD4FC, w.DS, 0xD7D6, 0xB0)


def seg_232F(w, args):
    for place in range(1, 0xB1):
        club = w.ds(0xD7D5 + place)
        clubs = w.far(0xD7C2)
        record = 0x3E * club - 0x3E
        state = w.far(0xD7D2)
        if w.byte(state, 1) != 1:
            rank = w.byte(clubs, record + 0x33)
            level = w.byte(clubs, record + 0x37)
            if level > 0x7F:
                level -= 0x100
            goal = w.ds(0x21A + level)
            fans = w.ds(0xD935 + club)
            w.set_ds(0xD935 + club, ((3 * fans + 3 + goal - rank) & 0xFFFF) >> 2)


def seg_3524(w, args):
    bp = w.bp
    w.call('01EF:2EFA', bp)
    while True:
        if len(w.calls) // len(w.ceiling):
            raise OverflowError('the loop does not end')
        w.call('01EF:3377', bp)
        member = w.ds_word(0xD1DA + 2 * w.local(bp - 2))
        w.call('01EF:2FF3', member, bp)
        w.call('232A:052F', w.DS, 0x6322, w.DS, 0xDD5C)
        w.call('26C9:0A12', w.ds_word(0xDD5E), w.ds_word(0xDD5C), w.ds_word(0xDD5A), w.ds_word(0xDD58), 0xFA0)
        w.call('232A:099B')
        key = w.ds(0xDE88)
        leave = key == 1
        if key in (8, 13):
            w.set_ds(0xDE88, 6)
            w.call('232A:0EC4', w.DS, 0x27F, 3)
            w.call('01EF:2EFA', bp)
        elif key in (7, 14, 15):
            w.set_ds(0xDE88, 5)
            w.call('232A:0EC4', w.DS, 0x27F, 3)
            w.call('01EF:2EFA', bp)
        elif key == 2:
            state = w.far(0xD7D2)
            manager = w.byte(state, 4)
            club = w.ds(0xDCB9 + manager)
            member = w.ds_word(0xD1DA + 2 * w.local(bp - 2))
            staff = w.far(0xDCC8)
            if w.byte(staff, 4 * member) == club:
                w.call('01EF:32DE', member, bp)
            else:
                w.call('01EF:311D', member, bp)
        else:
            w.call('232A:0FD7', w.DS, 0x27E, w.DS, 0x27C, 0x14, 0xC8)
        if leave:
            break


def seg_3B5C(w, args):
    start, kind, _parent = args
    number = 1
    if start + 0xC7 < 0x10000:
        for index in range(start, start + 0xC8):
            staff = w.far(0xDCC8)
            entry = 4 * index
            w.set_byte(staff, entry + 3, kind)
            if number <= 0xB0:
                w.set_byte(staff, entry, number)
            else:
                w.set_byte(staff, entry, 0)
            club = w.byte(staff, entry)
            if club != 0:
                group = w.byte(staff, entry + 3)
                if group > 0x7F:
                    group -= 0x100
                w.set_word(w.far(0xD7C2), 0x3E * club + 2 * group - 0x16, index)
            if w.byte(staff, entry) == 0:
                w.set_byte(staff, entry + 2, w.call('232A:076D', 0x2C))
            else:
                if w.byte(staff, entry + 3) == 1:
                    first = w.call('232A:076D', 0x20)
                    second = w.call('232A:076D', 0x20)
                    handicap = 0x20
                else:
                    first = w.call('232A:076D', 0x20)
                    second = w.call('232A:076D', 0x20)
                    handicap = 0
                club = w.byte(staff, entry)
                rank = w.byte(w.far(0xD7C2), 0x3E * club - 0xB)
                value = (0xB1 - rank - handicap + second - first) & 0xFFFF
                high = 0
                if value > 0x7FFF:
                    high = 0xFFFF
                rating = w.call('24BC:04C0', 0, 1, high, value)
                w.set_byte(staff, entry + 2, min(rating & 0xFF, 0xB0))
            number += 1


def seg_3CB1(w, args):
    bp = w.bp
    register = w.entry_ax
    for kind in range(5):
        register = w.call('01EF:3B5C', 1 + 0xC8 * kind, (register & 0xFF00) | kind, bp)


def seg_4A8F(w, args):
    week, flag, _parent = args
    if flag & 0xFF != 0:
        w.call('06E8:1384', week, 6)
    w.call('06E8:1384', week, 7)
    w.call('06E8:1384', week, 8)
    number = week & 0xFF
    if number >= 10 and number <= 22:
        w.call('1B55:3D6D', week)


def seg_4D08(w, args):
    bp = w.bp
    state = w.far(0xD7D2)
    w.call('232A:0085')
    w.set_byte(state, 4, 1)
    w.set_byte(state, 0, w.byte(state, 0) + 1)
    if w.ds(0xA26A + w.byte(state, 0)) == 0:
        w.call('24BC:0222', state[0], (state[1] + 0x30) & 0xFFFF, 0x14, 0)
        w.call('24BC:0222', state[0], (state[1] + 0x44) & 0xFFFF, 0x14, 0)
    w.call('0AB9:EAB6', w.byte(state, 0))
    w.call('01EF:4ACD', bp)
    week = w.byte(state, 0)
    kind = w.ds(0xA26A + week)
    if kind >= 3 and kind <= 4 and week != 0x25 and week != 0x33:
        result = w.call('06E8:106A', week)
        w.call('06E8:0AD1', result, w.ds(0xA26A + w.byte(state, 0)))
    elif week == 12:
        w.call('01EF:4A8F', 0x14, 1, bp)
    elif week == 22:
        w.call('01EF:4A8F', 0x1B, 1, bp)
    elif week == 33:
        w.call('01EF:4A8F', 0x27, 0, bp)
    elif week == 43:
        w.call('01EF:4A8F', 0x30, 0, bp)
    elif week == 53:
        w.call('06E8:1384', 0x39, 6)
    w.call('06E8:067E')
    for number in (1, 2):
        w.call('1998:16B1', number)
    w.call('1998:15FA')
    w.call('01EF:01B2')
    w.call('06E8:3A1D')
    for number in (1, 2):
        if w.call('1B55:36B5', number) & 0xFF != 0:
            w.call('1B55:378A', number)
    if w.byte(state, 0) % 6 == 0:
        w.call('1B55:6E74')
    if w.byte(state, 0) == 0x3A:
        if w.call('232A:06E5', 0x01EF, 0x4CB6) & 0xFF != 0:
            w.call('1B55:7991')
        for number in (1, 2):
            w.call('01EF:29CE', number)
        w.call('01EF:25FD')
        w.call('01EF:2CD1')
    else:
        for number in (1, 2):
            w.call('01EF:29CE', number)
    w.call('01EF:3A66')
    if w.byte(state, 0) in (9, 18, 25, 31, 37, 43, 48, 53, 57):
        w.call('1B55:7164')
        if w.byte(state, 0) > 9 and w.byte(state, 0) < 0x30:
            w.call('01EF:37A6')
    w.set_byte(state, 4, 1)
    for club in range(1, 0xB1):
        if club == w.ds(0xDCBA) or club == w.ds(0xDCBB):
            flag = 1
        else:
            week = w.byte(state, 0)
            fixture = w.byte(w.far(0xD7CA), 0xAE * club + 3 * (week + 1) - 0xB1)
            flag = 0
            if fixture >= 3 and fixture <= 4 or fixture == 6:
                if (week + 1) & 0xFF in (0x25, 0x33, 0x39):
                    flag = 1
        w.set_byte(w.far(0xD7C2), 0x3E * club - 4, flag)


RULES = {'2142': seg_2142, '22CE': seg_22CE, '232F': seg_232F, '3524': seg_3524, '3B5C': seg_3B5C, '3CB1': seg_3CB1, '4A8F': seg_4A8F, '4D08': seg_4D08}
