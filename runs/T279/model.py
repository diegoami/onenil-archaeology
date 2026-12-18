"""T279: the rule of the squad routines `0AB9:BB79`, `BBA8`, `C056` and `1B55:5975`, `59C1` (a model, checked against the routines' machine code).

A routine is `rule(name, args, st, script)`: `args` the words in the order pushed (a far pointer as the pair (segment, offset)), `st` the state {'ds': the 64 KiB data segment, 'regions': {'rows15', 'table', 'teams', 'screen', 'ids':
the bytes the far pointers name}, 'frame': the window of the parent's frame (32 bytes below `bp`, 32 above)}, `script` {stub: [answers]}: the stubs `232A:052F`, `26C9:0A12` and `232A:099B` answer nothing that is read. It returns
(the value or None, the calls made in order, the state after).
"""
FL = 0x20                                  # the bytes of the frame window below `bp`
DS_SEG = 0x2864                               # the data segment's paragraph: a far pointer into it is `('ds', offset)`
SCREEN, ROWS15, TABLE, TEAMS = 0xDD5C, 0xD7BE, 0xD7D2, 0xD7C2      # the far pointers in the data segment (the offset word)
LISTS = 20                                 # ids in a list


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def s8(v):
    v &= 0xFF
    return v - 256 if v & 0x80 else v


def pointer(seg, off):
    return ('ds', off) if seg == DS_SEG else ('?', seg, off)


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    frame = bytearray(st['frame'])
    calls = []

    def fw(k):
        return frame[FL + k] | frame[FL + k + 1] << 8

    def fill(at, value, count):                 # `24BC:034B(ptr, value, count)`: `count` bytes, every second one from the byte after `ptr` (`inc di` and `stosb` each step)
        for i in range(count):
            reg['screen'][(at + 1 + 2 * i) & 0xFFFF] = value

    def bb79():
        t = ds[(0xCAD + frame[FL - 0xE]) & 0xFFFF]
        fill(u16(ds, SCREEN) + 2 * t + 0x3BE, 0x70, 1)

    def bba8():
        t = ds[(0xCB4 + s8(frame[FL - 2])) & 0xFFFF]
        fill(u16(ds, SCREEN) + 2 * t + 0x77E, 0x70, frame[FL - 2] + 2)

    def c056(msg):
        calls.append(('052F', ('ds', SCREEN), pointer(*msg)))
        calls.append(('052F', ('ds', SCREEN), ('ds', 0x4EDA)))
        calls.append(('0A12', (u16(ds, SCREEN + 2), u16(ds, SCREEN)), (u16(ds, 0xDD5A), u16(ds, 0xDD58)), 0xFA0))
        calls.append(('099B',))

    def count(words):                           # `5975`: the ids of a list whose row has the state 3 add one to the word at `frame - 6`
        for i in range(LISTS):
            pid = words(i)
            if pid and reg['rows15'][(u16(ds, ROWS15) + 15 * pid + 0xD) & 0xFFFF] == 3:
                frame[FL - 6], frame[FL - 5] = (fw(-6) + 1) & 0xFF, (fw(-6) + 1) >> 8 & 0xFF

    def c5975(ptr):
        count(lambda i: u16(reg['ids'], ptr[1] + 2 * i))

    def c59c1():
        frame[FL - 6] = frame[FL - 5] = 0
        tb = u16(ds, TABLE)
        club = reg['table'][(tb + 4) & 0xFFFF]
        rec = u16(ds, TEAMS) + 0x3E * ds[(0xDCB9 + club) & 0xFFFF] - 0x3E
        count(lambda i: u16(reg['teams'], rec + 2 * i))
        count(lambda i: u16(reg['table'], tb + 0x28 * club + 0x30 + 2 * i))
        return int(fw(-6) >= 0xB)

    value = None
    if name == 'BB79':
        bb79()
    elif name == 'BBA8':
        bba8()
    elif name == 'C056':
        c056(args[0])
    elif name == '5975':
        c5975(args[0])
    elif name == '59C1':
        value = c59c1()
    else:
        raise KeyError(name)
    return value, calls, {'ds': ds, 'regions': reg, 'frame': bytes(frame)}
