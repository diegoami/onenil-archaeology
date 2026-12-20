"""T385: the rule of the match engine's shown-match routine `0AB9:E1F2(club, week)` (a model, checked against the routine's machine code).

`rule(name, args, ds, maps, fixtures, rows, players, table, script)`: `args` = (club, week) in the order pushed; `ds` the 64 KiB data segment (changed on a copy); `maps` the three screen buffers `DS:D08A`, `D092`, `D096` point at; `fixtures` the calendar
`DS:D7CA` points at (club * 0xAE + week * 3 - 0xB1: the status byte, the opponent, the venue byte); `rows` the clubs' 62-byte rows `DS:D7C2` points at (twenty player words first); `players` the 15-byte player records `DS:D7BE` points at; `table` the table `DS:D7D2` points at (its byte
+0xF2); `script` {stub: [answers]} for what the routine calls and the model does not compute: `1B55:0E7A(club)` and `4F89(word)` (the low bytes), and the others answer nothing: the near `19CA`, `88DA`, `9CAC(club)`, `9EF3(club)`, `A23C(side)`, `86E9`, `DA41`, `D5D6(1)`, `DB68`,
`E008(link)`, `B570`, the far `1998:00BA`, `045C(flag, 0)`, `0C7A`, `00CD`, `232A:026C`, `1B55:284E`. The block move `26C9:0A12` and the fill `24BC:0222` run as the machine code does. Returns (the calls made in order, ds, maps); each call carries the state the routine has set
(the venue flags, the two clubs, the flags) as the harness reads it.
"""
DS_SEG = 0x2864
STATE = (0x0D29, 0x0D2A, 0xD6E4, 0xD6E6, 0x0D91, 0xD0B8, 0xD0C4, 0xD0C6, 0x0D18)       # the bytes read at each stub call
CLUBS, COUNTS, SQUAD = 0xD6E4, 0xD6E0, 0xD198      # the club words of the two sides; the number of players of a side; the 20 bytes a side the routine fills
COPY = 0xFA0
ANSWERING = ('0E7A', '4F89')


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def put16(buf, at, v):
    buf[at & 0xFFFF], buf[(at + 1) & 0xFFFF] = v & 0xFF, (v >> 8) & 0xFF


def rule(name, args, ds, maps, fixtures, rows, players, table, script):
    if name != 'E1F2':
        raise ValueError(name)
    club, week = args
    ds = bytearray(ds)
    maps = [bytearray(m) for m in maps]
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args, *[ds[a] for a in STATE]))
        answers = queue.get(stub, [])
        if not answers:
            if stub in ANSWERING:
                raise ValueError('the script is exhausted')
            return None
        return answers.pop(0)

    ask('00BA')
    entry = (club * 0xAE + week * 3 + 0xFF4F) & 0xFFFF
    put16(ds, CLUBS + 2, club)
    put16(ds, CLUBS, fixtures[(entry + 1) & 0xFFFF])
    venue = fixtures[(entry + 2) & 0xFFFF]
    ds[0x0D2A] = 1 if venue >> 4 == 1 else 0
    ds[0x0D29] = 1 if venue & 0xF == 1 else 0
    ask('19CA')
    put16(ds, 0xD0C4, 0)
    put16(ds, 0xD0C6, 0xFFFF)
    ask('88DA')
    ask('026C', 0x37, 0x28, 0xD148, DS_SEG)
    ds[SQUAD:SQUAD + 0x28] = bytes(0x28)
    for side in range(2):
        owner = u16(ds, CLUBS + 2 * side)
        if not ask('0E7A', owner) & 0xFF:
            ask('9CAC', owner)
            ask('9EF3', owner)
            ask('A23C', side)
    put16(ds, 0xD142, 0)
    put16(ds, 0xD0CC, 0)
    put16(ds, 0xD0CE, 0)
    ask('86E9')
    ask('284E')
    ask('DA41')
    ds[0x0D91] = 1
    ds[0xCF5E:0xCF5E + 0x14] = bytes(0x14)
    ds[0xD1CC] = 0
    ds[0xD074] = 0
    ds[0xD075] = 0
    ask('D5D6', 1)
    drawn, background, spare = maps
    drawn[:COPY] = background[:COPY]                    # the routine also copies the background to the third buffer here: the third buffer is copied over again below, before anything reads it
    for side in range(2):
        first = (u16(ds, CLUBS + 2 * side) * 0x3E - 0x3E) & 0xFFFF
        for place in range(1, 21):
            word = u16(rows, first + 2 * place - 2)
            if word != 0:
                ds[(0xD197 + side * 0x14 + place) & 0xFFFF] = players[(word * 0xF + 6) & 0xFFFF]
        last = ds[COUNTS + side] + 11
        for place in range(12, last + 1):               # the routine tests that the count is above 0 before each ask: it always is (the count falls by at most one a step and there are as many steps)
            if ask('4F89', u16(rows, first + 2 * place - 2)) & 0xFF:
                ds[COUNTS + side] -= 1
    if table[0xF2] == 0:
        ds[0xD0B8] = 1
        ask('DB68')
    ask('E008', 'link')
    spare[:COPY] = drawn[:COPY]
    ask('045C', 0, 1 if ds[0xD084] != club else 0)
    ask('B570')
    ask('0C7A')
    ds[0x0D18] = 0
    ds[0x0D91] = 0
    ask('00CD')
    return calls, ds, [bytes(drawn), bytes(background), bytes(spare)]
