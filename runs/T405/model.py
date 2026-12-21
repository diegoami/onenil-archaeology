"""T405: the rule of the marking assignment `0AB9:10B9` from the club and side data to `placed[k]`, with the strings `1000` searches (a model, checked against the machine code with `26C9:0C6F` and `0BFE` real).

`mark(state, data, values)` as T387's, with `values` holding `count` and `present` only. It returns (the events, the data segment, the frame of the last side): the frame is the three arrays `placed` (bp - 0x28 + k - 1 for k = 1..11), `theirs`
(a Pascal string at bp - 0x1C: its length 10, then the other side's player classes for j = 2..11) and `own` (a Pascal string at bp - 0x10: its length 10, then this side's own player classes for j = 2..11).
`char(byte)` is `26C9:0C6F`: the string of one character. `pos(sub, text)` is `26C9:0BFE`: the first position (1-based) of `sub` in `text`, 0 when `sub` is empty, longer than `text`, or absent.
"""
ENTRY = 0xCCEF
BAND = {0xC: 0, 0xD: 0, 9: 1, 0xA: 1, 0xB: 1, 5: 2, 6: 2, 7: 2, 8: 2, 1: 3, 2: 4, 3: 4, 4: 4}      # the class `v` of an opponent: the call of 1000 (0..4, in the order made: (0xC,0xD), (9,0xB), (5,8), (1,1), (2,4)) that may place him
TABLE = 0x9B0                                                      # DS:09B0 + 14 i + v: the character of the byte class v in table i


def word(data, at):
    return data[at & 0xFFFF] | data[(at + 1) & 0xFFFF] << 8


def char(byte):
    return bytes([1, byte & 0xFF])


def pos(sub, text):
    if not sub or len(sub) > len(text):
        return 0
    return bytes(text).find(bytes(sub)) + 1


def mark(state, data, values):
    data = bytearray(data)
    events = []
    frame = {}

    def pid_of(record):
        return word(data, record + 0xE)

    def entry(side, j):
        return (ENTRY + 0x19 * (data[0xD56 + side] + j)) & 0xFFFF

    def put(record, value):
        data[(record + 0x14) & 0xFFFF:(record + 0x16) & 0xFFFF] = (value & 0xFFFF).to_bytes(2, 'little')

    def club_word(side, m):
        club = data[0xD6E4 + 2 * side]
        rec = state['clubs'][club]
        return rec[2 * m - 2] | rec[2 * m - 1] << 8

    def count(pid, number):
        events.append(('count', (state['p15'][pid][0xB], number)))
        return values['count'].pop(0) & 0xFF

    def present(record):
        events.append(('present', (record,)))
        return values['present'].pop(0) & 0xFF

    def klass(record):
        return state['p8'][pid_of(record)][6]

    for side in range(2):
        other = int(side == 0)
        put(entry(side, 1), 0)
        if klass(entry(side, 2)) == 1:
            put(entry(side, 2), 0)
        own, theirs, placed = {}, {}, {}
        for j in range(2, 12):
            record = entry(side, j)
            if klass(record) != 1 and count(pid_of(record), 7) == 0:
                own[j] = 0 if present(record) else klass(record)       # the class of the player: 0 when he marks or is absent
            else:
                own[j] = 0
            record2 = entry(other, j)
            theirs[j] = 0 if present(record2) != 0 else klass(record2)
        for j in range(2, 12):
            record = entry(side, j)
            if count(pid_of(record), 7) != 0:
                for m in theirs:
                    if club_word(other, m) == word(data, record + 0x14):
                        theirs[m] = 0
        for band in sorted(set(BAND.values())):
            for i in range(1, 5):
                for j in range(11, 1, -1):
                    v = theirs[j]
                    if BAND.get(v) != band:
                        continue
                    place = pos(char(data[(TABLE + 14 * i + v) & 0xFFFF])[1:], bytes(own[k] for k in range(2, 12)))
                    if place == 0:
                        continue
                    own[place + 1] = 0
                    theirs[j] = 0
                    placed[place + 1] = j
        for j in range(2, 12):
            record = entry(side, j)
            pid = pid_of(record)
            if count(pid, 7) == 0:
                put(record, 0)
            if count(pid, 7) != 0:
                continue
            club = data[0xD6E4 + 2 * side]
            events.append(('count', (state['clubs'][club][57], 8)))
            if values['count'].pop(0) & 0xFF == 0:
                continue
            if j in placed:
                put(record, club_word(other, placed[j]))
            else:
                put(record, 0)
        frame = {'placed': bytes(placed.get(k, 0) for k in range(1, 12)), 'theirs': bytes([10]) + bytes(theirs[j] for j in range(2, 12)), 'own': bytes([10]) + bytes(own[j] for j in range(2, 12))}
    return events, bytes(data), frame
