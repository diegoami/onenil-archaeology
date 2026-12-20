"""T365: the rules of two routines of the match engine's side change, `0AB9:4EAA` and `53D7` (a model, checked against the routines' machine code).

`rule(name, args, ds, rec, script)`: no arguments (`4EAA` is given the far pointer to the harness's record, `53D7` a static link), `ds` the 64 KiB data segment (changed on a copy), `rec` the record `4EAA` names, `script` {stub: [answers]}
for what the routines call and the model does not compute: `0AB9:4E5C()`, `1CD6()` (a byte), `32DA(rec)`, `1F99(rec)` (the low byte), `1ECC(rec)` (a signed byte), `1E28(k, rec)`, `1DB7(b)`, `6D83()` (the low byte), `1CBB(rec)`,
`5083(w, b, w)`, `6DC0()`, `52B6()`, `1998:02DF(DS:DD58)`, `24BC:0D1C(n)` (the low byte) and `0D3F()` (the low byte). `24BC:0402` (the signed byte clamp) runs as the machine code does. It returns (the calls made in order, ds, rec).
"""
DS_SEG = 0x2864
REC_SEG, REC_OFF = 0x4E00, 0x0010              # the harness's record
ADOPTED, HUMAN, SHIFT = 0xD1CA, 0xD09F, 0xD0C4   # DS:D1CA a byte (set: `4E5C` only); DS:D09F the human side; DS:D0C4 + k two byte counters (k a signed byte)
RECORDS, RECORD = 0xCCEF, 0x19                 # the 25-byte records at DS:CCEF
SIDE, WORD_AT, FIRST, SECOND = 7, 8, 8, 9      # the record `4EAA` is given: byte +7 the side, the word +8, the bytes +8 and +9
PICK_ODDS = 0x10                               # `24BC:0D1C(0x10)`
SIGNED = 0xA338                                # DS:A338 + b: a signed-byte table
FIVE, SIX = 5, 6                               # the factors of the signed steps
LIMIT = 6                                      # the absolute value of the first byte at which `4E5C` is called
CLAMPS = (0xCF47, -0x26, 0x26), (0xCF46, -1, 1)    # `24BC:0402(DS:cf47, -0x26, 0x26)` and `(DS:cf46, -1, 1)`
SCREEN = 0xDD58                                # `1998:02DF` is given DS:DD58
NOTICE_PLAIN, NOTICE_ADOPTED = 0x26, 0x27
KINDS = (0x24, 0x25)                           # `1E28(0x24, ...)` when `0D3F` is non-zero, else 0x25
FIRST_ROW = 0xD56                              # DS:0D56 + k: the first record of side k
LOCK, FROZEN = 0xD0B9, 0xD0A1                  # bytes
LAST = 0xD0B2                                  # a word passed to `5083`


def s8(b):
    return b - 256 if b >= 128 else b


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def rule(name, args, ds, rec, script):
    ds, rec = bytearray(ds), bytearray(rec)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    if name == '4EAA':
        if ds[ADOPTED]:
            ask('4E5C')
        elif rec[SIDE] != ds[HUMAN]:
            first = ds[(SHIFT + (1 if ask('1CD6') & 0xFF == 0 else 0)) & 0xFFFF]
            second = ds[(SHIFT + s8(ask('1CD6') & 0xFF)) & 0xFFFF]
            if second < first:
                ask('32DA', REC_SEG, REC_OFF)
            else:
                at = (RECORDS + RECORD * ds[HUMAN]) & 0xFFFF
                rec[WORD_AT], rec[WORD_AT + 1] = ds[at], ds[(at + 1) & 0xFFFF]
        elif ask('1F99', REC_SEG, REC_OFF) & 0xFF or ask('0D1C', PICK_ODDS) & 0xFF:
            step = FIVE * s8(ask('1ECC', REC_SEG, REC_OFF) & 0xFF)
            if s8(rec[SECOND]) & 0xFFFF != step & 0xFFFF:
                rec[SECOND] = (FIVE * s8(ask('1ECC', REC_SEG, REC_OFF) & 0xFF)) & 0xFF
            elif abs(s8(rec[FIRST])) == LIMIT:
                ask('4E5C')
            else:
                rec[FIRST] = (SIX * s8(ds[(SIGNED + (0 if s8(rec[FIRST]) >= 0 else 1)) & 0xFFFF])) & 0xFF
    elif name == '53D7':
        for at, low, high in CLAMPS:
            ds[at] = max(low, min(high, s8(ds[at]))) & 0xFF
        if ds[ADOPTED]:
            side = 1 if ask('1CD6') & 0xFF == 0 else 0
            notice = NOTICE_ADOPTED
        else:
            side = ask('1CD6') & 0xFF
            notice = NOTICE_PLAIN
        ds[(SHIFT + s8(side)) & 0xFFFF] = (ds[(SHIFT + s8(side)) & 0xFFFF] + 1) & 0xFF
        ask('02DF', DS_SEG, SCREEN)
        other = (RECORDS + RECORD * (ds[(FIRST_ROW + (1 if side == 0 else 0)) & 0xFFFF] + 1)) & 0xFFFF
        ask('1E28', KINDS[0] if ask('0D3F') & 0xFF else KINDS[1], DS_SEG, other)
        if ds[LOCK]:
            ask('1DB7', notice)
        elif ds[FROZEN] and not ask('6D83') & 0xFF:
            ask('1DB7', notice)
            ds[(SHIFT + s8(side)) & 0xFFFF] = (ds[(SHIFT + s8(side)) & 0xFFFF] - 1) & 0xFF
            ask('6DC0')
            ask('02DF', DS_SEG, SCREEN)
            return calls, ds, bytes(rec)
        else:
            place = ask('1CBB', DS_SEG, (RECORDS + RECORD * ds[HUMAN]) & 0xFFFF)
            ask('5083', place, ds[HUMAN], u16(ds, LAST))
        ask('52B6')
    else:
        raise ValueError(name)
    return calls, ds, bytes(rec)
