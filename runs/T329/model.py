"""T329: the rule of four leaves of the watched engine, `0AB9:ABD9`, `0AB9:DB68`, `1998:02DF` and `1998:0B76` (a model, checked against the routines' machine code).

`rule(name, args, ds, rows, rec, script)`: `args` the words the routine takes (`ABD9`: [player, flag], the first pushed first; the others none), `ds` the 64 KiB data segment (changed on a copy), `rows` the 8-byte rows `DS:D7BA`
points at, `rec` the record `02DF` is given a far pointer to, `script` {stub: [answers]} for what the routines call and the model does not compute: `232A:0098`, `0EC4`, `041B`, `07C9`, `030C`, `1998:045C` and the near
`0AB9:10B9`. It returns (the value or None, the calls made in order, ds, rows, rec).
"""
SEG = 0x0AB9
DS_SEG = 0x2864
NOTICE = ('cs', 0xABB6)                        # `ABD9`: the far pointer to the message the routine passes to `232A:0098`
KEY = 0xDE88                                   # `ABD9` leaves a key code here for `232A:0EC4` (6 or 5), then 0
SHOWN = 0xD91                                  # `ABD9`: a byte; when not 0 the near routine `10B9` is called last
BUSY, SWITCH, LOCK, HOLD, SHOWING = 0xD074, 0xD0AE, 0xD0B9, 0xD0B8, 0xD1CC     # `DB68`: the bytes and the word it reads (0xD075 is set with 0xD074)
FLAG = 0xD075
PROMPT = (0xE, SEG, 0xDB5F, 0x19, 0x1E, DS_SEG, 0xDD58)     # `DB68`: the seven words of the prompt call `232A:041B`
LOW, HIGH = 0xD0C4, 0xD0C5                     # `02DF`: the two numbers written (bytes)
WIDTH = 0x70
COLUMNS, LINE = (2, 4), 0x13
SHIFT, TABLE = 0xD6DD, 0xD58                   # `0B76`: the byte at DS:D6DD and the table DS:0D58 it indexes (a signed byte)
EXTRA = 0xB


def s8(b):
    return b - 256 if b >= 128 else b


def rule(name, args, ds, rows, rec, script):
    ds, rows = bytearray(ds), bytearray(rows)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    value = None
    if name == 'ABD9':
        who, flag = args
        if who & 0xFFFF:
            row = (who << 3) & 0xFFFF
            if not ask('0098', NOTICE, 1 if rows[row + 7] == 0 else 0) & 0xFF:
                ds[KEY] = 6 if flag & 0xFF else 5
                rows[row + 6] = (rows[row + 6] + 1) & 0xFF
                ask('0EC4', ('rows', row + 6), 0xE, ds[KEY], rows[row + 6])
                rows[row + 6] = (rows[row + 6] - 1) & 0xFF
                ds[KEY] = 0
                if ds[SHOWN]:
                    ask('10B9')
    elif name == 'DB68':
        if not (ds[BUSY] or (ds[SWITCH] | ds[SWITCH + 1]) == 0 or ds[LOCK]):
            if ds[HOLD]:
                ds[BUSY], ds[FLAG], ds[SHOWING] = 1, 1, 0
                ask('045C', 0, 1)
            else:
                if not ds[SHOWING]:
                    ask('041B', *PROMPT)
                ds[SHOWING] = 1
    elif name == '02DF':
        for column, source in zip(COLUMNS, (HIGH, LOW)):
            ask('07C9', WIDTH, 'local', 0, ds[source])
            ask('030C', column, LINE, 'rec')
    elif name == '0B76':
        value = (ds[(TABLE + s8(ds[SHIFT])) & 0xFFFF] + EXTRA + ds[SHIFT]) & 0xFFFF
    else:
        raise ValueError(name)
    return value, calls, ds, bytes(rows), bytes(rec)
