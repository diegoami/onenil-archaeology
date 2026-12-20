"""T400: the rule of the match event step `0AB9:6849(record)` and of `0AB9:6CCE(n)` (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` ((segment, offset),) for `6849`, (n,) for `6CCE`; `st` {'ds': the 64 KiB data segment, 'regions': players, clubs, rec, 'frame', 'ax'}, `script` {the callee's name: [AX answers]}.
The callees are stubs: a call is (its name, the words it reads, in the order pushed). It returns (None, the calls made in order, the state after).
"""
PLAYERS = 0x20              # DS:D7BA, the 8-byte player records
CLUBS = 0x40                # the offset the club table's pointer holds (DS:D7C2)
CLUBS_SEG = 0x5400          # and its segment
CLUB_SIZE = 0x3E
PLAYER_GROUP = 0            # a player's byte +0: his club
PLAYER_KIND = 6             # a player's byte +6
EVENT_PLAYER = 0xE          # the event record's word +0xE: a player id
EVENT_SIDE = 7              # its byte +7
STRIKES = 0xD0B4            # DS:D0B4, a word counted up to 5
TALLY = 0xD0DB              # DS:D0DB + 10 side
LIMIT = 5
FLAG = 0xD6E2               # DS:D6E2, set to 1
SIDE_FLAGS = 0xD6E0         # DS:D6E0 + side
EVENT_RECORDS = 0xCCEF      # DS:CCEF + 0x19 n
EVENT_SIZE = 0x19
CURRENT_EVENT = 0xD0A0      # DS:D0A0, the event number
EVENT_PLAYER_AT = 0xCCFD    # DS:CCFD + 0x19 n: the event's player id (a word)
TALLY_B = 0xD0D8            # DS:D0D8 + 10 (n < 12)
CURRENT = 0xCF46
FIRST_HALF = 0xC            # an event number below 12 is in one list


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    players = st['regions']['players']
    rec = st['regions']['rec']
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def byte(at):
        return ds[at & 0xFFFF]

    def word(at):
        return ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 8

    def helper(stub, *words):
        calls.append((stub, *words))
        return (queue.get(stub) or [0]).pop(0)

    def player(number, field):
        return players[(PLAYERS + number * 8 + field) & 0xFFFF]

    def signed(value):
        return value - 256 * (value >> 7 & 1)

    if name == '6849':
        (pointer,) = args
        segment, offset = pointer

        def field(k):
            return rec[(offset + k) & 0xFFFF]

        def field_word(k):
            return field(k) | field(k + 1) << 8

        if not helper('1CA1', *pointer) & 0xFF:
            if helper('6489', helper('1CBB', *pointer)) & 0xFF:
                helper('1E28', 0x34, *pointer)
                helper('1394', field_word(EVENT_PLAYER))
                helper('6305', field(EVENT_SIDE))
                helper('67D0', 0xFFFE, 1, *pointer)
                if word(STRIKES) < LIMIT:
                    ds[STRIKES:STRIKES + 2] = ((word(STRIKES) + 1) & 0xFFFF).to_bytes(2, 'little')
                side = signed(helper('1CBB', *pointer) & 0xFF)
                ds[(TALLY + 10 * side) & 0xFFFF] = (byte(TALLY + 10 * side) + 1) & 0xFF
                number = field_word(EVENT_PLAYER)
                club = player(number, PLAYER_GROUP)
                if not helper('0E7A', club) & 0xFF:
                    helper('A94B', CLUBS_SEG, (CLUBS + CLUB_SIZE * club - CLUB_SIZE) & 0xFFFF, field(EVENT_SIDE), helper('1CBB', *pointer), 1)
                elif not player(number, PLAYER_KIND) or byte(SIDE_FLAGS + signed(helper('1CBB', *pointer) & 0xFF)):
                    ds[FLAG] = 1
    elif name == '6CCE':
        (number,) = args
        ds[CURRENT_EVENT] = number & 0xFF
        event = EVENT_RECORDS + EVENT_SIZE * byte(CURRENT_EVENT)
        if helper('20F5', word(event), 0x2864, event) & 0xFF and helper('0D3F') & 0xFF:
            return None, calls, {'ds': ds, 'regions': {k: bytes(v) for k, v in st['regions'].items()}, 'frame': bytearray(st['frame'])}
        helper('1DB7', 0x37)
        helper('1DE2', 0x35)
        helper('6935', 1)
        at = TALLY_B + 10 * int(byte(CURRENT_EVENT) < FIRST_HALF)
        ds[at] = (ds[at] + 1) & 0xFF
        done = helper('20F5', word(CURRENT), 0x2864, event) & 0xFF
        helper('69B8')
        if done:
            number = word(EVENT_PLAYER_AT + EVENT_SIZE * byte(CURRENT_EVENT))
            if not helper('0E7A', player(number, PLAYER_GROUP)) & 0xFF:
                helper('53C6', number)
            helper('5A56')
        else:
            helper('5B21')
    else:
        raise KeyError(name)
    return None, calls, {'ds': ds, 'regions': {k: bytes(v) for k, v in st['regions'].items()}, 'frame': bytearray(st['frame'])}
