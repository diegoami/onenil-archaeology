"""T324: the rule of the club browser `0006:07A1(mode)` and the routines it runs as machine code (`060F`, `0540`, `0685`, `075D`, `0645`, `0149`), a model checked against the routines' machine code.

`rule(name, args, st, script)`: `args` (mode,), `st` {'ds': the 64 KiB data segment, 'regions': {'table', 'teams', 'cal', 'keys': the bytes the far pointers `DS:D7D2`, `D7C2`, `D7CA`, `D7B6` point at}, 'frame', 'ax'},
`script` {stub name: [answers]}: `232A:099B` the keys (left in `DS:DE88`; the key 1 when none is left), `26C9:1986` the actions, `232A:0EC4` the bytes it writes at its pointer, `1B55:0E7A`, `1B55:1B8E`, `0006:01D0`, `232A:0098` the answers of the others (0 when none is left).
The stubs' names are `SEG:ADDR`. It returns (None, the calls made in order, the state after).
"""
TEAMS, TABLE, CAL, KEYS = 0xD7C2, 0xD7D2, 0xD7CA, 0xD7B6      # the far pointers in the data segment (the offset word; the segment is the word after it)
MANAGER_CLUB = 0xDCB9                                         # the club of the manager m is the byte `DCB9 + m`
CLUB_IDS = 0xD7D5                                             # the club of the place i is the byte `D7D5 + i`
KEY = 0xDE88
DS_SEG, SS_SEG = 0x2864, 0x9000
BP = 0xFFE8                                                   # the browser's frame pointer in the harness
BUFFER_PTR, BUFFER2_PTR, SCREEN = 0xDD5C, 0xDD58, 0xFA0


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


class Loops(Exception):
    pass


def rule(name, args, st, script):
    if name != 'BROWSER':
        raise KeyError(name)
    mode = args[0] & 0xFF
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    queue = {k: list(v) for k, v in script.items()}
    calls = []
    table = u16(ds, TABLE)
    work = bytearray(ds)                                                  # the sort works on the list in the data segment, which `24BC:01C2` copies into the frame first and back at the end: the list is as before

    def answer(stub, default=0):
        return queue[stub].pop(0) if queue.get(stub) else default

    def stub(stub_name, *words):
        calls.append((stub_name, *words))

    def game(k):
        return reg['table'][(table + k) & 0xFFFF]

    def place(i):                                                         # the club of the place i (after the sort)
        return work[(CLUB_IDS + i) & 0xFFFF]

    def key_of(club):
        return reg['keys'][(u16(ds, KEYS) + club - 1) & 0xFFFF]

    def sort(lo, hi):                                                     # `0540`: a quicksort of the places lo ... hi by the clubs' keys
        i, j = lo, hi
        pivot = key_of(place((lo + hi & 0xFFFF) >> 1))
        while True:
            while key_of(place(i)) < pivot:
                i += 1
            while key_of(place(j)) > pivot:
                j -= 1
            if i <= j:
                work[(CLUB_IDS + i) & 0xFFFF], work[(CLUB_IDS + j) & 0xFFFF] = place(j), place(i)
                i += 1
                j -= 1
            if i > j:
                break
        if lo < j:
            again(lo, j)
        if i < hi:
            again(i, hi)

    def again(lo, hi):                                                    # the recursion: only a range of two places or more (the listing's guards)
        assert hi - lo
        sort(lo, hi)

    # 060F: the places from 0x50 on are sorted from the first place whose club the cup test 1B8E refuses
    i = 0x50
    while True:
        stub('1B55:1B8E', place(i))
        if answer('1B55:1B8E') & 0xFF == 0:
            sort(i, 0xB0)
            break
        if i == 0xB0:
            break
        i += 1
    manager = game(4)
    club_of_manager = ds[(MANAGER_CLUB + manager) & 0xFFFF]

    # 0685: the page and the cursor of the manager's club
    page, cursor = 1, 1
    if mode == 4:
        club = reg['cal'][(u16(ds, CAL) + (club_of_manager * 0xAE & 0xFFFF) + 3 * (game(0) + 1) - 0xB0) & 0xFFFF]
    else:
        club = club_of_manager
    if club == 0:
        page = 0x11
    else:
        lasts = [k + 1 for k in range(0xB0) if place(k + 1) == club]
        if lasts:
            last = max(lasts)
            page = (last - 1 >> 4 << 4) + 1
            cursor = (last - 1) % 16 + 1
    if mode == 2:                                                         # 075D: the byte DS:00E2 from the game record's byte +0
        ds[0xE2] = 1 if game(0) < 0x10 else 0x11 if game(0) < 0x20 else 0x21 if game(0) < 0x30 else 0x31
    flag2 = mode <= 1 or 4 <= mode <= 5
    flag4 = mode in (1, 4, 5)
    while True:
        stub('01EF:49EE', page)
        index = (cursor + page - 1) & 0xFFFF
        club = place(index)
        ah = 0
        flag5 = False
        if ds[0x8606] == 0 and mode == 5:
            ah = index >> 8
            if index < 0x51:
                stub('1B55:0E7A', club)
                ans = answer('1B55:0E7A')
                ah = ans >> 8
                flag5 = ans & 0xFF == 0
        if mode == 2:
            stub('0006:02CA', club)
            answer('0006:02CA')
        elif mode == 3:
            stub('06E8:1E98', club)
            answer('06E8:1E98')
        elif flag2:
            stub('0AB9:9702', club, ah << 8 | (1 if mode == 0 else 0))
        if mode == 0:                                                     # 0645: the legend and the manager number
            stub('232A:052F', DS_SEG, 0x7148, DS_SEG, BUFFER_PTR)
            stub('232A:07C9', 0, manager)
            stub('232A:041B', 0x4F, SS_SEG, BP - 0x1BE - 6 - 0x100, 0x19, 0x4E, DS_SEG, BUFFER_PTR)
        elif flag5:
            stub('232A:052F', DS_SEG, 0x63A8, DS_SEG, BUFFER_PTR)
        stub('232A:0203', (cursor + 4) & 0xFFFF, 2, 0x11)
        stub('26C9:0A12', u16(ds, BUFFER_PTR + 2), u16(ds, BUFFER_PTR), u16(ds, BUFFER2_PTR + 2), u16(ds, BUFFER2_PTR), SCREEN)
        stub('232A:099B')
        ds[KEY] = answer('232A:099B', 1) & 0xFF
        done = ds[KEY] == 1
        stub('26C9:1986', ds[KEY])
        act = answer('26C9:1986') & 0xFF
        if act == 0xB:
            if mode != 2:
                cursor = 1
            elif ds[0xE2] != 1:
                ds[0xE2] = (ds[0xE2] - 0x10) & 0xFF
        elif act == 0xC:
            if mode != 2:
                cursor = 0x10
            elif ds[0xE2] != 0x31:
                ds[0xE2] = (ds[0xE2] + 0x10) & 0xFF
        elif act in (5, 6):
            stub('232A:0EC4', SS_SEG, BP - 0xD, 0x10)
            cursor = answer('232A:0EC4') & 0xFF
        elif act == 7:
            page = (page - 0x10) & 0xFFFF if page != 1 else ds[(flag4 + 2) & 0xFFFF]
        elif act == 8:
            page = (page + 0x10) & 0xFFFF if ds[(flag4 + 2) & 0xFFFF] != page else 1
        elif act == 9:
            page = 1
        elif act == 0xA:
            page = ds[(flag4 + 2) & 0xFFFF]
        elif act == 2:
            if mode == 0:                                                 # 0149(club, the done flag)
                said = 1 if manager == 2 and ds[0xDCBA] == club else 0
                stub('232A:0098', said, 0x0006, 0x012A)
                done = answer('232A:0098') & 0xFF == 0
                if done:
                    ds[(MANAGER_CLUB + manager) & 0xFFFF] = club & 0xFF
            elif mode == 3:
                done = True
            elif mode == 2:
                stub('1B55:4119', club)
                answer('1B55:4119')
            elif flag5:
                stub('0006:01D0', club)
                if answer('0006:01D0') & 0xFF:
                    done = True
        elif act == 0xD:
            if flag2:
                stub('1B55:3108')
        elif act == 4:
            stub('0006:0112')
        elif act == 0x20:
            if mode == 0:
                stub('0AB9:AD43', u16(ds, TEAMS + 2), (u16(ds, TEAMS) + (club * 0x3E & 0xFFFF) - 0x3E) & 0xFFFF, 0)
            else:
                stub('01EF:0F98', club)
        if done:
            break
    return None, calls, {'ds': ds, 'regions': reg, 'frame': bytearray(st['frame'])}
