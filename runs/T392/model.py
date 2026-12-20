"""T392: the rule of the yes/no prompt `06E8:3082` and of the club pairing of the calendar `1B55:3D6D` (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` for `3082` ((segment, offset), (segment, offset), word) in the order pushed, for `3D6D` (week,); `st` {'ds': the 64 KiB data segment, 'regions': clubs, cal, 'frame', 'ax'}, `script` {'keys': the keys the prompt reads, '076D': [AX], '0E7A': [AX], '3CE5': [AX]}.
The callees are stubs: a call is (its name, the words it reads, in the order pushed). It returns (the value, the calls made in order, the state after); the value of `3082` is its AL.
"""
KEY = 0xDE88                # DS:DE88, the key read
KEYS = 0xA2CA               # DS:A2CA, the set of the keys the prompt accepts (a Pascal set: 32 bytes)
YES = 0x59                  # 'Y'
DEFAULT_KEY = 0x59          # the key the harness stores when its script is empty
TABLE = 0xD7D6              # DS:D7D6, 0xB0 club numbers (the pairing table)
TABLE_SIZE = 0xB0
SORTED = 0xD7D5             # DS:D7D5 + position: the table sorted by the clubs' position byte
CLUB_SIZE = 0x3E
POSITION = 0x33             # the club record's position byte
STRENGTH = 0x37             # the club record's byte +0x37 (compared as signed with 5)
LIMIT = 5
CLUBS = 0x40                # the offset the club table's pointer holds (DS:D7C2)
CAL = 0x180                 # the offset the calendar's pointer holds (DS:D7CA)
CAL_SIZE = 0xAE             # the bytes of a club's calendar
CAL_BACK = 0xB0              # the calendar byte read is 0xB0 below the club's entry for the week
PAIRS = 0x1153              # DS:1153 + 16 i + j, the pairing table
SLOTS = 0x1263              # DS:1263 + t, the 11 offsets of a round
ROUNDS = 0x10


def strong(value):
    """A byte of 5 or more as a signed byte: 5 ... 0x7F."""
    return LIMIT <= value < 0x80


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    clubs = st['regions']['clubs']
    cal = st['regions']['cal']
    queue = {k: list(v) for k, v in script.items()}
    calls = []
    value = None

    def helper(stub, *words):
        calls.append((stub, *words))
        return (queue.get(stub) or [0]).pop(0)

    if name == '3082':
        ptr_a, ptr_b, number = args
        while True:
            helper('2FB1', *ptr_a, *ptr_b, number)
            key = (queue.get('keys') or [DEFAULT_KEY]).pop(0) & 0xFF
            key = bytes([key]).upper()[0]          # a letter a ... z is read as the capital
            ds[KEY] = key
            if ds[KEYS + (key >> 3)] & (1 << (key & 7)):
                break
        value = int(key == YES)
    elif name == '3D6D':
        (week,) = args
        original = bytes(ds[TABLE:TABLE + TABLE_SIZE])

        def record(club, field):
            return clubs[(CLUBS + CLUB_SIZE * club - CLUB_SIZE + field) & 0xFFFF]

        def calendar(club):
            return cal[(CAL + CAL_SIZE * club + 3 * week - CAL_BACK) & 0xFFFF]

        for club in original:
            ds[SORTED + record(club, POSITION)] = club
        helper('3C82')
        draw = helper('076D', 0x1E)
        for i in range(1, ROUNDS + 1):
            for j in range(1, ROUNDS + 1):
                if ds[PAIRS + 16 * i + j] != draw:
                    continue
                for t in range(1, 12):
                    a = ds[SORTED + ds[SLOTS + t] + i]
                    c = ds[SORTED + ds[SLOTS + t] + j]
                    if strong(record(a, STRENGTH)) and strong(record(c, STRENGTH)):
                        continue
                    if calendar(a) or calendar(c):
                        continue
                    ax = helper('0E7A', a)
                    go = False
                    if not ax & 0xFF:
                        ax = helper('0E7A', c)
                        go = not ax & 0xFF
                    if not go:
                        ax = helper('3CE5', a, c, week)
                        go = bool(ax & 0xFF)
                    if go:
                        high = ax & 0xFF00
                        helper('3B99', a | high, c | high, week & 0xFF | high, 2, 0)
        ds[TABLE:TABLE + TABLE_SIZE] = original
    else:
        raise KeyError(name)
    return value, calls, {'ds': ds, 'regions': {k: bytes(v) for k, v in st['regions'].items()}, 'frame': bytearray(st['frame'])}
