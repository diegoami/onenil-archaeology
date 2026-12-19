"""T297: the rule of the scout screen `01EF:0EA4` (with `01EF:0E7D`) and the notice `1B55:6EDF` (a model, checked against the routines' machine code).

A routine is `rule(name, args, st, script)`: `args` the words in the order pushed except the frame pointer (a far pointer as the pair (segment, offset)), `st` the state {'ds': the 64 KiB data segment, 'regions': {'teams',
'table', 'p8', 'text': the bytes the far pointers `DS:D7C2`, `D7D2`, `D7BA` point at, and a region of letters}, 'frame': the 64 bytes around the caller's frame pointer, 'ax': AX at the entry}, `script`
{'0DB2': [(key, done)], '0FD7': [(byte, word)]}. The stubs (`232A:0085`, `052F`, `099B`, `041B`, `26C9:0A12`, `1B55:0EE3`, `01EF:0572`, `0D49`, `0DB2`, `232A:0FD7`) answer 0 and only the last two write
(see the oracle). It returns (None, the calls made in order, the state after).
"""
TEAMS, TABLE, P8 = 0xD7C2, 0xD7D2, 0xD7BA       # the far pointers in the data segment (the offset word; the segment is the word after it)
LIST, COUNT = 0xD1DA, 0xD686                    # the id list: the word i at `D1DA + 2 i`; the count
MANAGER_CLUB = 0xDCB9                           # the club of the manager m is the byte `DCB9 + m`
KEY = 0xDE88
BUFFER = 0xDD5C
SCREEN = 0xFA0
DS_SEG = 0x2864                                 # the data segment's paragraph: a far pointer into it is `('ds', offset)`
FRAME = 32
TEXT_SEG = 0x6000                               # the segment of the region of letters (the oracle's)


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    frame = bytearray(st['frame'])
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def fw(k):
        return frame[FRAME + k] | frame[FRAME + k + 1] << 8

    def manager_club():
        return ds[(MANAGER_CLUB + reg['table'][(u16(ds, TABLE) + 4) & 0xFFFF]) & 0xFFFF]

    def c0e7d(local):                                # `0E7D`: the locals of the screen routine are reset, the list is built for `kind`
        local['w2'], local['b5'] = 1, 1
        calls.append(('0085',))
        calls.append(('0572', local['kind']))

    if name == '6EDF':
        seg, off = args[0]
        src = ds if seg == DS_SEG else reg['text']
        base = off if seg == DS_SEG else off
        count = min(src[base & 0xFFFF], 0x50)
        text = bytes([count]) + bytes(src[(base + 1 + i) & 0xFFFF] for i in range(count))
        calls.append(('052F', ('ds', BUFFER), ('ds', 0x2B70)))
        calls.append(('0EE3', ds[(MANAGER_CLUB + fw(8)) & 0xFFFF], 1, 1))
        calls.append(('052F', ('ds', BUFFER), ('ds', 0x4EDA)))
        calls.append(('041B', 0xF, ('str', tuple(text)), 0x17, 1, ('ds', BUFFER)))
        calls.append(('0A12', (u16(ds, BUFFER + 2), u16(ds, BUFFER)), (u16(ds, 0xDD5A), u16(ds, 0xDD58)), SCREEN))
        calls.append(('099B',))
    elif name == '0E7D':
        local = {'kind': frame[FRAME - 6], 'w2': 0, 'b5': 0}
        c0e7d(local)
        frame[FRAME - 2], frame[FRAME - 1], frame[FRAME - 5] = local['w2'] & 0xFF, local['w2'] >> 8, local['b5']
    elif name == '0EA4':
        if manager_club() != 0:
            level = reg['teams'][(u16(ds, TEAMS) + (manager_club() * 0x3E & 0xFFFF) - 7) & 0xFFFF]
            local = {'kind': int(1 <= level <= 4), 'w2': 0, 'b5': 0}
            c0e7d(local)
            while True:
                w4 = local['b5'] + local['w2'] - 1 & 0xFFFF
                key, done = queue['0DB2'].pop(0) if queue.get('0DB2') else (0, 1)
                calls.append(('0DB2', local['w2'], local['b5'], local['kind'], ('ss',)))
                ds[KEY] = key & 0xFF
                if ds[KEY] == 2:
                    if u16(ds, COUNT) > 0:
                        pid = u16(ds, LIST + 2 * w4)
                        calls.append(('0D49', pid))
                        if reg['p8'][(u16(ds, P8) + (pid << 3 & 0xFFFF)) & 0xFFFF] == manager_club():
                            c0e7d(local)
                elif ds[KEY] in (7, 8):
                    local['kind'] ^= 1
                    c0e7d(local)
                else:
                    calls.append(('0FD7', u16(ds, COUNT), 0x14, ('ss',), ('ss',)))
                    if queue.get('0FD7'):
                        local['b5'], local['w2'] = queue['0FD7'].pop(0)
                        local['b5'] &= 0xFF
                        local['w2'] &= 0xFFFF
                if done & 0xFF:
                    break
    else:
        raise KeyError(name)
    return None, calls, {'ds': ds, 'regions': reg, 'frame': frame}
