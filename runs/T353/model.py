"""T353: the rule of the match engine's event-window routine `0AB9:6305` (a model, checked against the routine's machine code).

`rule(name, args, ds, table2, script)`: `args` [i] (a record number), `ds` the 64 KiB data segment (changed on a copy), `table2` the table `DS:D7D2` points at (its byte +2 is read), `script` {stub: [answers]} for what the routine calls
and the model does not compute: `0AB9:72BB(rec)`, `79ED()`, `1998:00D6(b)`, `24BC:0C58()`, `232A:099B()`, `0AB9:6E28(rec)` and `1F99(rec)` (the low byte of its answer), a record being the far pointer (the data segment, its offset).
It returns (the calls made in order, ds).
"""
DS_SEG = 0x2864
RECORDS, RECORD = 0xCCEF, 0x19                 # the 25-byte records at DS:CCEF
SHOWN, STATE, DELAY, STAMP = 0, 0x13, 0x14, 8  # a record: the word +0 (the shown mark), the byte +0x13, the word +0x14, the word +8
CURRENT, CLOCK = 0xD2E, 0xD30                  # words: the mark and the clock the record is given
BUSY = 0xCF53                                  # set to 1
HOLD, KEYS, FROZEN = 0xD0B8, 0xD0BA, 0xD074    # bytes
ACTIVE = 0xC                                   # the record's state during the window
SCREEN = 0x16                                  # the records 1 ... 0x16 are redrawn on each round
TABLE2_BYTE = 2


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def put16(buf, at, v):
    buf[at & 0xFFFF], buf[(at + 1) & 0xFFFF] = v & 0xFF, v >> 8


def rule(name, args, ds, table2, script):
    if name != '6305':
        raise ValueError(name)
    ds = bytearray(ds)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    rec = (RECORDS + RECORD * args[0]) & 0xFFFF
    if u16(ds, rec + SHOWN) == u16(ds, CURRENT):
        return calls, ds
    ds[BUSY] = 1
    ds[(rec + STATE) & 0xFFFF] = ACTIVE
    put16(ds, rec + DELAY, 0)
    put16(ds, rec + STAMP, u16(ds, CLOCK))
    hold, keys = ds[HOLD], ds[KEYS]
    ds[HOLD] = ds[KEYS] = 0
    if ds[FROZEN] == 0:
        while True:
            ask('72BB', DS_SEG, rec, ds[(rec + STATE) & 0xFFFF], ds[HOLD], ds[KEYS])
            for k in range(1, SCREEN + 1):
                ask('79ED')
                ask('00D6', table2[TABLE2_BYTE])
                if ask('0C58') & 0xFF:
                    ask('099B')
                other = (RECORDS + RECORD * k) & 0xFFFF
                ask('6E28', DS_SEG, other, ds[(other + STATE) & 0xFFFF], ds[HOLD], ds[KEYS])
            if ask('1F99', DS_SEG, rec, ds[(rec + STATE) & 0xFFFF], ds[HOLD], ds[KEYS]) & 0xFF:
                break
    ds[KEYS], ds[HOLD] = keys, hold
    put16(ds, rec + SHOWN, u16(ds, CURRENT))
    if ds[FROZEN] == 0:
        ask('6E28', DS_SEG, rec, ds[(rec + STATE) & 0xFFFF], ds[HOLD], ds[KEYS])
    ds[(rec + STATE) & 0xFFFF] = 0
    return calls, ds
