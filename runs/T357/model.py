"""T357: the rule of the match engine's entity placement `0AB9:6E28` (a model, checked against the routine's machine code).

`rule(name, args, ds, map_a, map_b, script)`: no arguments (the record is the far pointer (the data segment, `DS:CD3A`) the harness pushes), `ds` the 64 KiB data segment (changed on a copy), `map_a` and `map_b` the two pitch maps `DS:D08A` and
`D092` point at (64 KiB each), `script` {stub: [answers]} for what the routine calls and the model does not compute: `0AB9:02D7(rec)`, `1F0C(rec)` (the low byte), `1ECC(rec)` (a byte), `20F5(w, rec)` (the low byte), the near
`0AB9:0000(b)` (the low byte) and `1998:0A16(DS:CF46)` (T310; the two bytes of its record are recorded). It returns (the calls made in order, ds, map_a).
"""
DS_SEG = 0x2864
REC = 0xCD3A                                   # DS:CD3A: the record (the harness's)
NEW, OLD, KIND, OWNER, MARK = 0, 2, 4, 7, 0x10   # the record: bytes/words +0 (new cell), +2 (old cell), +4 (the kind word), +7 (the side), +0x10 (the step)
CURRENT = 0xD2E                                # a word: the mark that means "not on the pitch"
SIDE = 0xD09F                                  # a byte: the human side
CELLS, ROW, SHIFT = 0x90E, 0xA0, 2             # the maps: cell (x, y) at 0x90E + 0xA0 y + 2 x
PLACED = 0xCF46                                # DS:CF46: the record `0A16` is given (a word, then the byte +1)
STEP = 0xCF47                                  # the byte the step marks move (the high byte of the word `PLACED`: the record's byte +1)
STEP_BACK, STEP_UP = (0x26, 0x24), (0xDA, 0xDC)


def s8(b):
    return b - 256 if b >= 128 else b


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def put16(buf, at, v):
    buf[at & 0xFFFF], buf[(at + 1) & 0xFFFF] = v & 0xFF, (v >> 8) & 0xFF


def cell(first, second):
    """The cell of the bytes (y, x) as the routine computes it: signed bytes, 16 bits."""
    return (s8(first) * ROW + SHIFT * s8(second) + CELLS) & 0xFFFF


def rule(name, args, ds, map_a, map_b, script):
    if name != '6E28':
        raise ValueError(name)
    ds, map_a = bytearray(ds), bytearray(map_a)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    ask('02D7', DS_SEG, REC)
    if u16(ds, REC + OLD) != u16(ds, CURRENT) and u16(ds, REC + OLD) != u16(ds, REC + NEW):
        at = cell(ds[REC + OLD], ds[REC + OLD + 1])
        put16(map_a, at, u16(map_b, at))
    put16(ds, REC + OLD, u16(ds, REC + NEW))
    if u16(ds, REC + NEW) != u16(ds, CURRENT):
        mine = 1 if ds[REC + KIND] == 1 and ds[SIDE] == ds[REC + OWNER] else 0
        put16(map_a, cell(ds[REC + NEW], ds[REC + NEW + 1]), mine + u16(ds, REC + KIND))
    if ask('1F0C', DS_SEG, REC) & 0xFF:
        put16(ds, PLACED, u16(ds, REC + NEW))
        skip = False
        if ask('0000', ds[REC + OWNER]) & 0xFF:
            skip = bool(ask('20F5', u16(ds, REC + NEW), DS_SEG, REC) & 0xFF)
        if not skip:
            step = ds[REC + MARK]
            if step in (1, 2, 5):
                ds[STEP] = (ds[STEP] + ask('1ECC', DS_SEG, REC)) & 0xFF
            elif step == 3:
                ds[STEP] = (ds[STEP] - 1) & 0xFF
            elif step == 4:
                ds[STEP] = (ds[STEP] + 1) & 0xFF
            if ds[STEP] == STEP_BACK[0]:
                ds[STEP] = STEP_BACK[1]
            if ds[STEP] == STEP_UP[0]:
                ds[STEP] = STEP_UP[1]
        ask('0A16', DS_SEG, PLACED, ds[PLACED], ds[STEP])
    return calls, ds, bytes(map_a)
