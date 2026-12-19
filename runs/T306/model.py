"""T306: the rule of the draw-list routines `06E8:0926`, `09AE`, `0A44` (with `24BC:01C2`) (a model, checked against the routines' machine code).

A routine is `rule(name, args, st, script)`: `args` the words in the order pushed except the frame pointer, `st` the state {'ds': the 64 KiB data segment, 'regions': {'table', 'cal': the bytes the far pointers `DS:D7D2` and
`D7CA` point at}, 'frame': the 64 bytes around the caller's frame pointer `f` (the byte at `f + k` is `frame[32 + k]`), 'ax': AX at the entry}, `script` {'1B8E': [AX], '1735': [AX], '4B1C': [AX]}. It returns (None, the
calls made in order, the state after).
"""
TABLE, CAL = 0xD7D2, 0xD7CA                     # the far pointers in the data segment (the offset word; the segment is the word after it)
LIST = 0xD4FB                                   # the list of clubs: the byte i at `D4FB + i` (i from 1)
CLUB_IDS = 0xD7D5                               # the club of the place i is the byte `D7D5 + i`
FRAME = 32


def u16(buf, at):
    return int.from_bytes(bytes([buf[at & 0xFFFF], buf[(at + 1) & 0xFFFF]]), 'little')


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    frame = bytearray(st['frame'])
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def fw(k):                                      # the word at f + k
        return int.from_bytes(frame[FRAME + k:FRAME + k + 2], 'little')

    def put_fw(k, value):
        frame[FRAME + k:FRAME + k + 2] = (value & 0xFFFF).to_bytes(2, 'little')

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) & 0xFF if answers else 0

    def c09ae():
        n = 2 if frame[FRAME + 8] in (0x25, 0x33) else 1
        count = fw(-4)
        for i in range(1, count + 1):
            calls.append(('4B1C', ds[(LIST + i) & 0xFFFF], n))
        if count == 2:                              # `24BC:01C2` (Move, two bytes): the first two clubs of the list go to the game record
            at = (u16(ds, TABLE) + (0xF if frame[FRAME + 6] == 3 else 0x11)) & 0xFFFF
            reg['table'][at & 0xFFFF], reg['table'][(at + 1) & 0xFFFF] = ds[LIST + 1], ds[LIST + 2]

    if name == '0926':
        put_fw(-4, 0x40)
        if frame[FRAME + 6] == 3:
            for i in range(0x11, 0x51):
                ds[(LIST + i - 0x10) & 0xFFFF] = ds[(CLUB_IDS + i) & 0xFFFF]
        else:
            count = 0
            for i in range(1, 0xB1):
                club = ds[(CLUB_IDS + i) & 0xFFFF]
                if ask('1B8E', club):
                    count += 1
                    ds[(LIST + count) & 0xFFFF] = club
                    if count == fw(-4):
                        break
    elif name == '09AE':
        c09ae()
    elif name == '0A44':
        w8, w6 = args
        put_fw(-4, w8)
        count = 0
        for i in range(1, 0xB1):
            club = ds[(CLUB_IDS + i) & 0xFFFF]
            at = u16(ds, CAL) + (club * 0xAE & 0xFFFF) + 3 * w6 + 0xFF4F
            if reg['cal'][(at + 1) & 0xFFFF] != 0 and reg['cal'][at & 0xFFFF] == frame[FRAME + 6]:
                if ask('1735', club, w6):
                    count += 1
                    ds[(LIST + count) & 0xFFFF] = club
        c09ae()
    else:
        raise KeyError(name)
    return None, calls, {'ds': ds, 'regions': reg, 'frame': frame}
