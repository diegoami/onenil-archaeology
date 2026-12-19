"""T300: the rule of the small screens `0006:0645`, `0006:0685`, `0006:144B` and `01EF:1FF2` (a model, checked against the routines' machine code).

A routine is `rule(name, args, st, script)`: `args` the words in the order pushed except the frame pointer (a far pointer as the pair (segment, offset); for `1FF2` the grid first, then the stored screen), `st` the state {'ds':
the 64 KiB data segment, 'regions': {'teams', 'table', 'cal', 'grid': the bytes the far pointers `DS:D7C2`, `D7D2`, `D7CA` point at and the grid of club numbers}, 'frame': the 64 bytes around the caller's frame pointer
(the byte at `bp + k` is `frame[32 + k]`), 'ax': AX at the entry}, `script` {'099B': [keys]}. The stubs (`232A:052F`, `041B`, `07C9`, `26C9:0A12`, `1B55:0EE3`, `232A:099B`) answer 0; `099B` leaves the next key in `DS:DE88`
(0 when there is none); `0EE3` also reports the byte `+0x37` of the club's record. It returns (None, the calls made in order, the state after).
"""
TEAMS, TABLE, CAL = 0xD7C2, 0xD7D2, 0xD7CA      # the far pointers in the data segment (the offset word; the segment is the word after it)
MANAGER_CLUB = 0xDCB9                           # the club of the manager m is the byte `DCB9 + m`
CLUB_IDS = 0xD7D5                               # the club of the place i is the byte `D7D5 + i`
KEY = 0xDE88
BUFFER = 0xDD5C
SCREEN = 0xFA0
DS_SEG = 0x2864                                 # the data segment's paragraph: a far pointer into it is `('ds', offset)`
FRAME = 32


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def far(seg, off):
    return ('ds', off) if seg == DS_SEG else ('ss',) if seg == 0x9000 else ('?', seg, off)


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    frame = bytearray(st['frame'])
    queue = {k: list(v) for k, v in script.items()}
    calls = []
    table = u16(ds, TABLE)

    def manager_club():
        return ds[(MANAGER_CLUB + reg['table'][(table + 4) & 0xFFFF]) & 0xFFFF]

    def record(club):                                # the offset of the byte `+0x37` of the club's record
        return (u16(ds, TEAMS) + (club * 0x3E & 0xFFFF) - 0x3E + 0x37) & 0xFFFF

    def c0ee3(club, row, col):
        calls.append(('0EE3', club, row, col, reg['teams'][record(club)]))

    value = None
    if name == '0645':
        calls.append(('052F', ('ds', BUFFER), ('ds', 0x7148)))
        calls.append(('07C9', 0, reg['table'][(table + 4) & 0xFFFF]))
        calls.append(('041B', 0x4F, ('ss',), 0x19, 0x4E, ('ds', BUFFER)))
    elif name == '144B':
        calls.append(('052F', ('ds', BUFFER), ('ds', 0x5066)))
        flag = reg['table'][(table + reg['table'][(table + 4) & 0xFFFF] + 0x18) & 0xFFFF]
        if flag == 0:
            calls.append(('052F', ('ds', BUFFER), ('ds', 0x516E)))
        else:
            calls.append(('052F', ('ds', BUFFER), ('ds', 0x55D6)))
            c0ee3(flag, 0xE, 0x1D)
    elif name == '0685':
        page, cursor = 1, 1
        if frame[FRAME + 6] == 4:
            week = reg['table'][table & 0xFFFF]
            club = reg['cal'][(u16(ds, CAL) + (manager_club() * 0xAE & 0xFFFF) + 3 * (week + 1) - 0xB0) & 0xFFFF]
        else:
            club = manager_club()
        if club == 0:
            page = 0x11
        else:
            ids = ds[CLUB_IDS + 1:CLUB_IDS + 0xB1]                       # the clubs of the 176 places; the last place of the club counts
            place = max([i for i, c in enumerate(ids, 1) if c == club], default=False)
            if place:
                page = (place - 1 >> 4 << 4) + 1
                cursor = (place - 1) % 16 + 1
        frame[FRAME - 8], frame[FRAME - 7], frame[FRAME - 0xD] = page, 0, cursor      # the page is at most 0xB1: the high byte of the word is 0
    elif name == '1FF2':
        (gseg, goff), (pseg, poff) = args[0], args[1]
        for key in queue.get('099B', []) + [0]:
            calls.append(('052F', ('ds', BUFFER), far(pseg, poff)))
            calls.append(('052F', ('ds', BUFFER), ('ds', 0x5A76)))
            for g in range(5):
                row = ds[0x212 + (g >= 3)]
                col = ds[0x214 + g]
                calls.append(('041B', ds[0xA23C + g], ('ds', 0xDCE6 + 16 * g), row - 1 & 0xFFFF, col, ('ds', BUFFER)))
                for k in range(1, 7):
                    club = reg['grid'][(goff + 6 * g + k - 1) & 0xFFFF]
                    if club:
                        row += 1
                        level = reg['teams'][record(club)]
                        reg['teams'][record(club)] = g
                        c0ee3(club, row, col)
                        reg['teams'][record(club)] = level
            calls.append(('0A12', (u16(ds, BUFFER + 2), u16(ds, BUFFER)), (u16(ds, 0xDD5A), u16(ds, 0xDD58)), SCREEN))
            calls.append(('099B',))
            ds[KEY] = 6 if key in (2, 0xC) else 5 if key == 0xB or 0xE <= key <= 0xF else key
            if ds[KEY] != 0xD:
                break
    else:
        raise KeyError(name)
    return value, calls, {'ds': ds, 'regions': reg, 'frame': frame}
