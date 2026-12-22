"""T377: the rule of the match engine's human selection screen `0AB9:7EF0` (a model, checked against the routine's machine code).

`rule(name, args, ds, maps, rows, frame, script)`: `ds` the 64 KiB data segment (changed on a copy), `maps` the four screen buffers `DS:D08A`, `D096`, `DD5C`, `DD58` point at, `rows` the rows table `DS:D7C2` points at (the 62 bytes of a club: eleven words of its players first),
`frame` the parent's frame (the bytes from link - 0x20 to link + 4: the side byte at link - 0x1F, the two 12-byte strings at link + 12 side - 0x1A: the length and the eleven picked slots), `script` {stub: [answers]} for what the routine calls and the model does not compute:
`1B55:4F89(w)` (the low byte), `0EA2(w)`, `1FF1(w, w, w)`, `0AB9:95B3(w)`, `232A:052F`, `041B`, `0203`, `0783`, `099B`, `0EC4(selection byte, 0xB)` (its answer: the low byte is written to `DS:DE88`, the key, the high byte to the selection byte) and `24BC:0C58()` (the low byte).
The side byte is 0 or 1 (it indexes the frame; the routine reads it as a signed byte). The strings and the runtime's routines (`26C9:0C6F`, `0BFE` (Pos), `0B53`, `0BD2`, `0B6D`, `0A12` and the clamp `24BC:048C`) run as the machine code does. Returns (the calls made in order, ds, maps, frame).
"""
DS_SEG, SPARE_SEG = 0x2864, 0x4D00        # the segment of the data (the arguments of the string calls), the segment `DS:D7B2` points at
LOW = 0x20                                 # the frame's first byte is link - 0x20
ROW_BYTES, ROW_CLUB = 0x3E, 0xD6E4         # the rows of a club; the club word of side k at DS:D6E4 + 2 k
PLAYERS, FIELD = 0xCCEF, 0xE               # the player records (25 bytes) at DS:CCEF, the word at +0xE
KEY, FLAG, SHIFT, DELTAS = 0xDE88, 0x9A2A, 0xD56, 0xA338     # the key; the toggled byte; the character base DS:0D56 + side; the clamp steps DS:A338 + (key == 6)
SLOTS, COPY = 11, 0xFA0
ANSWERING = ('4F89', '0EA2', '0EC4', '0C58')     # the stubs whose answer the routine uses; the others answer nothing


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def wrap(value, low, high, delta):
    """`24BC:042B` as the clamp `048C` runs it (signed words, the low byte stored)."""
    if delta > 0:
        value = value + delta if value + delta <= high else value + delta - high + low - 1
    else:
        value = value + delta if value + delta >= low else value + delta + high - low + 1
    return value & 0xFF


def rule(name, args, ds, maps, rows, frame, script):
    if name != '7EF0':
        raise ValueError(name)
    ds, frame = bytearray(ds), bytearray(frame)
    maps = [bytearray(m) for m in maps]
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args, ds[FLAG], ds[KEY]))
        answers = queue.get(stub, [])
        if not answers:
            if stub in ANSWERING:
                raise ValueError('the script is exhausted')
            return None
        return answers.pop(0)

    side = frame[LOW - 0x1F]
    base = LOW + 12 * side - 0x1A                      # the picked string: its length, then the slots
    club = u16(ds, ROW_CLUB + 2 * side)
    first = (club * ROW_BYTES - ROW_BYTES) & 0xFFFF

    def row(index):
        return u16(rows, first + 2 * index - 2)

    def char(selection):
        return (ds[SHIFT + side] + selection) & 0xFF

    def position(letter):
        return frame[base + 1:base + 1 + frame[base]].find(letter) + 1

    maps[1][:COPY] = maps[0][:COPY]
    saved = ds[FLAG]
    ds[FLAG] = 1
    selection, goal = 1, SLOTS
    for place in range(1, SLOTS + 1):
        if ask('4F89', row(place)) & 0xFF:
            goal -= 1
    ask('052F', 0xDD5C, DS_SEG, 0x1C6E, DS_SEG)
    around = ask('0EA2', club) & 0xFFFF
    ask('041B', 0xDD5C, DS_SEG, 1, 0x19, (club * 16 - 16) & 0xFFFF, SPARE_SEG, around)
    while True:
        ask('052F', 0xDD5C, DS_SEG, 0x1B5C, DS_SEG)
        ask('95B3', row(selection))
        for place in range(1, SLOTS + 1):
            if position(char(place)) == 0:
                ask('1FF1', 0x3C, place + 1, row(place))
        ask('0203', 0xE, 0x3B, selection + 1)
        for place in range(1, frame[base] + 1):
            ask('1FF1', 0x3C, place + 0xD, u16(ds, PLAYERS + frame[base + place] * 0x19 + FIELD))
        maps[3][:COPY] = maps[2][:COPY]
        ask('099B')
        answer = ask('0EC4', SLOTS, selection)
        ds[KEY] = answer & 0xFF
        selection = (answer >> 8) & 0xFF
        for _ in rows:                                 # the original loops until a free slot (the clamp may never reach one): the model gives up after as many steps as the table has bytes
            if not (position(char(selection)) > 0 or ask('4F89', row(selection)) & 0xFF):
                break
            step = ds[DELTAS + (1 if ds[KEY] == 6 else 0)]
            selection = wrap(selection, 1, SLOTS, step - 256 if step > 127 else step)
        else:
            raise ValueError('no free slot')
        if ds[KEY] == 2:
            letters = bytes(frame[base + 1:base + 1 + frame[base]]) + bytes([char(selection)])
            frame[base] = min(len(letters), SLOTS)
            frame[base + 1:base + 1 + frame[base]] = letters[:SLOTS]
            ask('0783', 6)
        elif ds[KEY] == 0xD:
            ds[FLAG] = 1 if ds[FLAG] == 0 else 0
        elif ds[KEY] == 1:
            if frame[base] > 0:
                frame[base] -= 1
        if frame[base] == goal:
            break
    # the routine ends by copying the second buffer back over the first (26C9:0A12 from DS:D096 to DS:D08A): nothing changes the second buffer after its first copy, so the first is
    # unchanged and the model leaves it (the mutant that drops the copy cannot be seen)
    ds[FLAG] = saved
    while ask('0C58') & 0xFF:
        ask('099B')
    ds[KEY] = 0
    return calls, ds, [bytes(m) for m in maps], bytes(frame)
