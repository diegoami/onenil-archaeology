"""T509 (F504): the rules of five routines of segment `1B55`, checked against their machine code.

`memory` maps a region name to a `bytearray`: the data segment `ds` and what its far pointers name (`club`
(`D7C2`), `game` (`D7D2`), `calendar` (`D7CA`), `screen` (`DD5C`), `backup` (`DD58`)). Each rule returns the calls
to the routines it does not run.
"""
DATA_SEG = 0x2864
CLUBS = 176
ORDER = 0xD7D5                      # DS: the clubs in the leagues' order, a byte a place (from 1)
HUMANS = (0xDCBA, 0xDCBB)
MANAGERS = 0xDCB9                   # DS: the humans' clubs indexed 1 and 2
MATRIX = 0x1153                     # DS: a 16 by 16 byte table, indexed 16 i + j with i and j from 1
ROUND_CODES = 0x126F                # DS: the code of each of the four rounds, from 1
OFFSETS = 0x1263                    # DS: offsets added to i and j, from 1
CODE_MAP = 0x89FD                   # DS: the third argument of `3B99` by the matrix code
CAP = 0x1088                        # DS: the reputation mark of a division
REPUTATION = 0xD9E5                 # DS: a byte a club
NAME, DIRECTORY, PATH = 0xD731, 0xD6EC, 0xD73E
SAVE_LINE = 0xF00                   # the screen's 25th line: 160 bytes


def pstring(region, at):
    return bytes(region[at + 1:at + 1 + region[at]])


def put(region, at, text, limit):
    text = text[:limit]
    region[at:at + 1 + len(text)] = bytes([len(text)]) + text


def row(club):
    return (62 * club - 62) & 0xFFFF


def signed_byte(value):
    return value - 256 if value >= 128 else value


def class_code(memory, value):
    """`0000`: the byte `DS:0E69 + x` for x up to 0x20, else 0x61."""
    x = value & 0xFF
    return memory['ds'][0x0E69 + x] if x <= 0x20 else 0x61


def ask_name(memory, typed, directory, file_name):
    """`0AE5`: the save's name is offered (the current file without its extension), typed by the player, `.1-0`
    added and split into the directory and the name."""
    ds = memory['ds']
    calls = [('052F', DATA_SEG, 0x0EC6, DATA_SEG, 0xDD5C)]
    memory['backup'][SAVE_LINE:SAVE_LINE + 160] = memory['screen'][SAVE_LINE:SAVE_LINE + 160]
    name = pstring(ds, NAME)
    dot = name.find(b'.') + 1
    put(ds, PATH, name[:max(dot - 1, 0)], 80)
    calls.append(('0C5C', pstring(ds, PATH), DATA_SEG, PATH, 0x50, 0x24, 0x2D, 0x19))
    put(ds, PATH, typed, 255)
    calls.append(('14EE', (pstring(ds, PATH) + b'.1-0')[:255], DATA_SEG, DIRECTORY))
    put(ds, DIRECTORY, directory, 255)
    put(ds, NAME, file_name, 255)
    put(ds, PATH, pstring(ds, DIRECTORY) + pstring(ds, NAME), 80)
    return calls


def raise_reputations(memory):
    """`2A7C`: each computer club of division 0 to 2 whose reputation is below the division's mark gains 5."""
    ds = memory['ds']
    for club in range(1, CLUBS + 1):
        if club in (ds[HUMANS[0]], ds[HUMANS[1]]):
            continue
        level = signed_byte(memory['club'][(row(club) + 0x37) & 0xFFFF])
        if level < 3 and ds[(CAP + level) & 0xFFFF] > ds[REPUTATION + club]:
            ds[REPUTATION + club] = (ds[REPUTATION + club] + 5) & 0xFF


def arrange(memory):
    """`3F0F`: the order array is rebuilt by each club's place (`+0x33`), the four rounds of the table are played
    through `3B99`, and the order is restored."""
    ds = memory['ds']
    saved = bytes(ds[ORDER + 1:ORDER + 1 + CLUBS])
    for i in range(1, CLUBS + 1):
        club = saved[i - 1]
        ds[ORDER + memory['club'][(row(club) + 0x33) & 0xFFFF]] = club
    calls = [('3C82',)]
    for round_ in range(1, 5):
        for i in range(1, 17):
            for j in range(1, 17):
                code = ds[MATRIX + 16 * i + j]
                if code and code == ds[ROUND_CODES + round_]:
                    for k in range(1, 12):
                        a = ds[(ORDER + ds[OFFSETS + k] + i) & 0xFFFF]
                        b = ds[(ORDER + ds[OFFSETS + k] + j) & 0xFFFF]
                        calls.append(('3B99', a, b, round_, 1, 0))
    ds[ORDER + 1:ORDER + 1 + CLUBS] = saved
    return calls


def schedule(memory):
    """`4019`: `3F0F`, then five `3B99` for every marked cell of the table; each human's club byte `+0x3A` := 1."""
    ds = memory['ds']
    calls = arrange(memory)
    for i in range(1, 17):
        for j in range(1, 17):
            code = ds[MATRIX + 16 * i + j]
            if code:
                for k in range(1, 6):
                    a = ds[(ORDER + ds[OFFSETS + k] + i) & 0xFFFF]
                    b = ds[(ORDER + ds[OFFSETS + k] + j) & 0xFFFF]
                    calls.append(('3B99', a, b, ds[CODE_MAP + code], 0, 0))
    for manager in (1, 2):
        club = ds[MANAGERS + manager]
        if club:
            memory['club'][(row(club) + 0x3A) & 0xFFFF] = 1
    return calls
