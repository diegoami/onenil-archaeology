"""T536: the rules F531 states for five finance and transfer routines and the local helpers they run. Each function takes the world `w` (the memory and the callees) and the words pushed to the routine."""


def record(w, club):
    """The 62-byte record of the club (1-based): the far pointer `DS:D7C2` plus `0x3E (club - 1)`."""
    seg, off = w.far(0xD7C2)
    return seg, (off + 0x3E * club - 0x3E) & 0xFFFF


def slot_of(w, rec, pid):
    """`1B55:5C6E`: the first of the 20 squad slots that holds the id, 0 when none."""
    for slot in range(1, 0x15):
        if w.word(rec, 2 * slot - 2) == pid:
            return slot
    return 0


def needs_keeper(w, club):
    """`06E8:2D45`: the quota of the club's level (`DS:0370`) is above the number of goalkeepers in its squad."""
    rec = record(w, club)
    keepers = 0
    for slot in range(1, 0x15):
        word = w.word(rec, 2 * slot - 2)
        if word != 0:
            if w.byte(w.far(0xD7BA), 8 * word + 7) == 0:
                keepers += 1
    level = w.byte(rec, 0x37)
    if level > 0x7F:
        level -= 0x100
    return w.ds(0x370 + level) > keepers


def seg_2DC6(w, args):
    pid, club = args
    rec = record(w, club)
    w.call('1B55:5C6E', pid, rec[0], rec[1])
    slot = slot_of(w, rec, pid)
    w.set_word(rec, 2 * slot - 2, 0)
    refill = w.byte(rec, 0x32) < 0xE
    if not refill and w.byte(w.far(0xD7BA), 8 * pid + 6) == 0:
        w.call('06E8:2D45', club)
        refill = needs_keeper(w, club)
    if refill:
        w.call('1B55:6170', club, slot, w.byte(w.far(0xD7BA), 8 * pid + 6))
        return
    sub = slot
    if slot <= 0xB:
        w.call('24BC:0222', w.DS, 0xD076, 0xE, 0)
        for k in range(0xC, w.byte(rec, 0x32) + 1):
            w.set_ds(0xD076 + w.byte(w.far(0xD7BA), 8 * w.word(rec, 2 * k - 2) + 7), k)
        sub = w.call('0AB9:9882', pid, rec[0], rec[1])
        if sub == 0:
            for k in range(0xC, w.byte(rec, 0x32) + 1):
                if w.word(rec, 2 * k - 2) != 0:
                    sub = k
        style = w.byte(w.far(0xD7BA), 8 * pid + 6)
        w.set_byte(w.far(0xD7BA), 8 * w.word(rec, 2 * sub - 2) + 6, style)
        w.call('24BC:0203', rec[0], rec[1] + 2 * sub - 2, rec[0], rec[1] + 2 * slot - 2, 2)
    size = w.byte(rec, 0x32)
    if sub > 0xB and size > sub:
        w.call('24BC:01C2', rec[0], rec[1] + 2 * sub, rec[0], rec[1] + 2 * sub - 2, 2 * (size - sub))
    size = w.byte(rec, 0x32)
    w.set_word(rec, 2 * size - 2, 0)
    w.set_byte(rec, 0x32, w.byte(rec, 0x32) - 1)


def seg_3378(w, args):
    pid, = args
    rec = record(w, w.byte(w.far(0xD7BA), 8 * pid))
    for k in range(w.byte(rec, 0x32), 0, -1):
        word = w.word(rec, 2 * k - 2)
        if word != 0 and word != pid and w.byte(w.far(0xD7BA), 8 * word + 7) == w.byte(w.far(0xD7BA), 8 * pid + 7):
            w.set_byte(w.far(0xD7BE), 0xF * word + 0xD, 2)
            break


def arrive(w, pid, buyer, slot, rec):
    """`06E8:2CEA`: the id takes the slot, the size rises, the player's club is the buyer, the value words are zeroed."""
    w.set_word(rec, 2 * slot - 2, pid)
    home = record(w, buyer)
    w.set_byte(home, 0x32, w.byte(home, 0x32) + 1)
    w.set_byte(w.far(0xD7BA), 8 * pid, buyer)
    w.set_word(w.far(0xD7BE), 0xF * pid, 0)
    w.set_word(w.far(0xD7BE), 0xF * pid + 2, 0)


def seg_3576(w, args):
    pid, frame = args
    w.set_local_word(frame - 8, w.byte(w.far(0xD7BA), 8 * pid))
    w.call('06E8:346F', pid, frame)
    buyer = w.local(frame - 6)
    rec = record(w, buyer)
    slot = w.byte(rec, 0x32) + 1
    w.call('06E8:2CEA', pid, buyer, slot, rec[0], rec[1])
    arrive(w, pid, buyer, slot, rec)
    w.call('1B55:6557', pid)
    if w.byte(w.far(0xD7BA), 8 * pid + 7) == 0 or w.call('24BC:0D3F') & 0xFF != 0:
        w.call('06E8:3378', pid)
        seg_3378(w, (pid,))


def seg_7B63(w, args):
    pid, club = args
    return 1 if w.byte(w.far(0xD7BA), 8 * pid + 4) - 0x60 > 0xB1 - w.byte(record(w, club), 0x33) else 0


def append(w, word):
    """`1B55:453D`: the list `DS:D1DA` holds at most 400 words; the count is `DS:D686`."""
    count = w.ds_word(0xD686)
    if count < 0x190:
        w.set_ds_word(0xD686, count + 1)
        w.set_ds_word(0xD1DA + 2 * w.ds_word(0xD686), word)


def seg_01B2(w, args):
    bp = w.bp
    flags = bp - 0xB6
    w.call('24BC:0222', w.SS, flags, 0xB1, 1)
    w.set_local_byte(flags + w.ds(0xDCBA), 0)
    w.set_local_byte(flags + w.ds(0xDCBB), 0)
    w.set_ds_word(0xD686, 0)
    for manager in range(1, w.byte(w.far(0xD7D2), 3) + 1):
        if w.ds(0xDCB9 + manager) != 0:
            w.set_byte(w.far(0xD7D2), 4, manager)
            offered = w.ds_word(0xD142 + 2 * manager)
            if offered != 0:
                w.call('1B55:453D', offered)
                append(w, offered)
            rec = record(w, w.ds(0xDCB9 + manager))
            w.call('01EF:0000', rec[0], rec[1], bp)
            seg, off = w.far(0xD7D2)
            w.call('01EF:0000', seg, off + 0x28 * manager + 0x30, bp)
    for place in range(1, 0xB1):
        club = w.ds(0xD7D5 + place)
        rec = record(w, club)
        if w.local_byte(flags + club) != 0:
            for slot in range(1, 0x15):
                word = w.word(rec, 2 * slot - 2)
                if word != 0:
                    seg, off = w.far(0xD7BE)
                    terms = seg, (off + 0xF * word) & 0xFFFF
                    if w.byte(terms, 0xD) == 2 and 0 < w.byte(terms, 8) < 0x80:
                        if w.byte(w.far(0xD7D2), 0) & 1 == w.byte(w.far(0xD7BA), 8 * word + 5) & 1:
                            w.call('1B55:453D', word)
                            append(w, word)
                    if w.byte(terms, 0xC) != 0:
                        w.set_byte(terms, 0xC, w.byte(terms, 0xC) - 1)
                        if w.byte(terms, 0xC) == 0:
                            drawn = w.call('24BC:0D1C', w.byte(rec, 0x32)) & 0xFF
                            if drawn == 0:
                                player = w.word(rec, 2 * slot - 2)
                                team = w.ds(0xD7D5 + place)
                                w.call('1B55:7B63', player, team)
                                drawn = seg_7B63(w, (player, team))
                            if drawn != 0:
                                w.set_byte(terms, 0xD, 2)
                            else:
                                w.call('1B55:6557', w.word(rec, 2 * slot - 2))


RULES = {'2DC6': seg_2DC6, '3378': seg_3378, '3576': seg_3576, '01B2': seg_01B2, '7B63': seg_7B63}
