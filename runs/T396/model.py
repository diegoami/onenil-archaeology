"""T396: the rule of `0AB9:9882` (a player's slot in the squad table), `1B55:4E81` (his group's kind) and the match tick `0AB9:7A02` (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` (id, (segment, offset)) for `9882`, (id,) for `4E81`, () for `7A02`; `st` {'ds': the 64 KiB data segment, 'regions': players, list, 'frame', 'ax'}, `script` {the callee's name: [AX answers]}.
The callees are stubs: a call is (its name, the words it reads, in the order pushed). It returns (the value, the calls made in order, the state after).
"""
DS = 0x2864
SS = 0x9000
BP = 0xFFE4                 # the frame pointer of 9882 in the harness (three words of arguments, a far call, `enter`)
PLAYERS = 0x20              # DS:D7BA, the 8-byte player records
GROUP = 7                   # the player record's byte +7
POSITION = 6                # the byte +6
KIND_TABLES = 0xBF6         # DS:0BF6 + 8 position: a count and that many indices
SLOT_OF = 0xD076            # DS:D076 + index: a slot number (0 = none)
SUBSTRING = 0xD9A           # DS:0D9A, the string looked for
THREE = 0x12BA              # DS:12BA + id % 3
KINDS = 0x129E              # DS:129E + 14 row + group
ROW = 14
# the match tick
ACTIVE, HALF, SELECT = 0xCF53, 0xCF54, 0xD0BB
LIMITS = 0xB2D              # DS:0B2D + 22 s + i
ROUND = 22
BOUND = 0xCF51
COUNTING = 0xCF47
LOOK = 0xCD08
EXPECT = 0xA338
TALLY = 0xD1C4
CURRENT = 0xCF46
SIDES = 0xD56
RECORDS = 0xCCEF            # DS:CCEF + 0x19 n, the 25-byte records
RECORD_SIZE = 0x19
ORDER = 0xB17               # DS:0B17 + i
LAST = 0xD09F
STOP = 0xD074
CLOCK = 0xD0BE


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    players = st['regions']['players']
    lst = st['regions']['list']
    queue = {k: list(v) for k, v in script.items()}
    calls = []
    value = None

    def byte(at):
        return ds[at & 0xFFFF]

    def word(at):
        return ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 8

    def helper(stub, *words):
        calls.append((stub, *words))
        return (queue.get(stub) or [0]).pop(0)

    def player(number, field):
        return players[(PLAYERS + number * 8 + field) & 0xFFFF]

    def kind(number):
        return byte(KINDS + ROW * byte(THREE + number % 3) + player(number, GROUP))

    if name == '4E81':
        value = kind(args[0])
    elif name == '9882':
        number, (_, offset) = args
        position = player(number, POSITION)
        table = KIND_TABLES + 8 * position
        helper('0C6F', SS, BP - 0x112, position)
        found = helper('0BFE', SS, BP - 0x112, DS, SUBSTRING)
        result = 0
        for j in range(1, byte(table) + 1):
            slot = byte(SLOT_OF + byte(table + j))
            if not slot:
                continue
            if found:
                member = lst[(offset + 2 * slot - 2) & 0xFFFF] | lst[(offset + 2 * slot - 1) & 0xFFFF] << 8
                if kind(member) != int(found > 3):
                    continue
            result = slot
        value = result
    elif name == '7A02':
        i = 0
        while True:
            i += 1
            if byte(ACTIVE):
                sel = int(bool(byte(HALF)) and not 1 <= byte(SELECT) <= 4)
                if byte(LIMITS + ROUND * sel + i) <= word(BOUND):
                    if byte(COUNTING):
                        look = helper('1ECC', DS, LOOK) & 0xFF
                        positive = int(byte(COUNTING) < 0x80)          # the byte is not 0 here: positive as a signed byte
                        at = TALLY + 2 * int(byte(EXPECT + positive) == look)
                        ds[at:at + 2] = ((word(at) + 1) & 0xFFFF).to_bytes(2, 'little')
                    helper('7423', DS, CURRENT)
                    helper('21D7')
                    side = int(not helper('1CD6') & 0xFF)
                    record = RECORDS + RECORD_SIZE * (byte(SIDES + side) + 1)
                    if 1 <= byte(SELECT) <= 4:
                        if not helper('1FB6', DS, record) & 0xFF:
                            if byte(record) != byte(CURRENT) or helper('207F', word(CURRENT), DS, record) & 0xFF:
                                helper('72BB', DS, record)
                    if not helper('46D4') & 0xFF:
                        for k in range(1, 0x17):
                            if byte(ACTIVE):
                                helper('4DFF', DS, RECORDS + RECORD_SIZE * k)
            record = RECORDS + RECORD_SIZE * byte(ORDER + i)
            if not helper('1CA1', DS, record) & 0xFF:
                helper('72BB', DS, record)
            if byte(ORDER + i) == byte(LAST):
                helper('21D7')
            helper('79ED')
            helper('0A16', DS, CURRENT)
            helper('78B7')
            if byte(STOP):
                break
            if i == 0x16:
                if word(CLOCK):
                    ds[CLOCK:CLOCK + 2] = ((word(CLOCK) - 2) & 0xFFFF).to_bytes(2, 'little')
                break
    else:
        raise KeyError(name)
    return value, calls, {'ds': ds, 'regions': {k: bytes(v) for k, v in st['regions'].items()}, 'frame': bytearray(st['frame'])}
