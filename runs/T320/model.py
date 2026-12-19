"""T320: the rule of the new game's order: the program entry `0000:0000`, the builder `01EF:3CDA` and the manager loop `0006:0B57` (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `st` {'ds': the 64 KiB data segment, 'regions': {'table', 'teams': the bytes the far pointers `DS:D7D2` (the game record) and `D7C2` (the 0x3E-byte team records) point at}, 'frame', 'ax'},
`script` {'1B55:0CF2': [AL]} (the opening question's answer: 0 for a new game), {'0006:07A1': [the club each manager's browser gives]}. The stubs' names are `SEG:ADDR`; they answer 0. It returns (None, the calls made in order, the state after); a run that reaches the halt
`26C9:0116` ends there with the call ('26C9:0116', AX).
"""
TABLE, TEAMS = 0xD7D2, 0xD7C2                   # the far pointers in the data segment (the offset word; the segment is the word after it)
MANAGER_CLUB = 0xDCB9                           # the club of the manager m is the byte `DCB9 + m`
CLUB_IDS = 0xD7D5                               # the club of the place i is the byte `D7D5 + i`
ENTRY_CALLS = ('26C9:0000', '24BC:1EEE', '245A:000D', '232A:12C0', '2317:0000', '2316:0000', '1B55:7BDE', '0AB9:ED8F', '0006:1E82')


def u16(buf, at):
    return int.from_bytes(bytes([buf[at & 0xFFFF], buf[(at + 1) & 0xFFFF]]), 'little')


class Halt(Exception):
    pass


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    queue = {k: list(v) for k, v in script.items()}
    calls = []
    table = u16(ds, TABLE)

    def record(club):                                # the offset of the club's 0x3E-byte record (clubs are numbered from 1)
        return (u16(ds, TEAMS) + (club * 0x3E & 0xFFFF) - 0x3E) & 0xFFFF

    def put(buf, at, data):
        for i, b in enumerate(data):
            buf[(at + i) & 0xFFFF] = b

    def c3cda():
        ds[0xDCBA] = ds[0xDCBB] = 0
        reg['table'][(table + 4) & 0xFFFF] = 1
        reg['table'][(table + 2) & 0xFFFF] = 7
        for i in range(0x11, 0x15):
            reg['teams'][(record(ds[(CLUB_IDS + i) & 0xFFFF]) + 0x38) & 0xFFFF] = ds[(0x2A1 + i) & 0xFFFF]
        for i in range(1, 0xB1):
            club = ds[(CLUB_IDS + i) & 0xFFFF]
            reg['teams'][(record(club) + 0x39) & 0xFFFF] = ds[(0x93F7 + ds[(0xD885 + club) & 0xFFFF]) & 0xFFFF]
        block = table + 0xA8
        n = 0x25
        src = [reg['table'][(block + k) & 0xFFFF] for k in range(n)]
        for k in range(n - 8, n):                                            # `24BC:0222(game + 0xC5, 8, 1)`: a fill of the block's last 8 bytes
            src[k] = 1
        for k in (0x18, 0x19, 0x15, 0x04):
            src[k] = 1
        put(reg['table'], block, src)
        put(reg['table'], block + n, src)                                    # `26C9:0A12(game + 0xA8, game + 0xCD, 0x25)`: a move of the block
        for stub in ('01EF:25FD', '01EF:3CB1', '01EF:2CD1'):
            calls.append((stub,))

    def c0b57():
        reg['table'][(table + 4) & 0xFFFF] = 0
        while True:
            m = reg['table'][(table + 4) & 0xFFFF] = (reg['table'][(table + 4) & 0xFFFF] + 1) & 0xFF
            calls.append(('0006:07A1', 0))
            ds[(MANAGER_CLUB + m) & 0xFFFF] = (queue['0006:07A1'].pop(0) if queue.get('0006:07A1') else 0) & 0xFF      # the club browser gives the manager his club
            club = ds[(MANAGER_CLUB + m) & 0xFFFF]
            if club == 0:
                calls.append(('26C9:0116', 0))
                raise Halt
            word = u16(reg['teams'], record(club) + 0x28)
            put(reg['table'], table + 2 * m + 3, [word & 0xFF, word >> 8])
            calls.append(('0006:0AA0', word))
            reg['teams'][(record(club) + 0x3A) & 0xFFFF] = 1
            calls.append(('01EF:27E1', m))
            if m == reg['table'][(table + 3) & 0xFFFF]:
                break
        reg['table'][(table + 4) & 0xFFFF] = 1

    try:
        if name == '3CDA':
            c3cda()
        elif name == '0B57':
            c0b57()
        elif name == 'ENTRY':
            for stub in ENTRY_CALLS:
                calls.append((stub,))
            calls.append(('1B55:0CF2',))
            if (queue['1B55:0CF2'].pop(0) if queue.get('1B55:0CF2') else 0) & 0xFF == 0:
                calls.append(('232A:0085',))
                c3cda()
                c0b57()
            calls.append(('0006:1B52',))
            calls.append(('26C9:0116', 0))
        else:
            raise KeyError(name)
    except Halt:
        pass
    return None, calls, {'ds': ds, 'regions': reg, 'frame': bytearray(st['frame'])}
