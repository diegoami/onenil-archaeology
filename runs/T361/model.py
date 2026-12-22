"""T361: the rule of the match engine's per-player action mark `0AB9:293A` (a model, checked against the routine's machine code).

`rule(name, args, ds, rows, rec, script)`: `args` [i] (a player number), `ds` the 64 KiB data segment (changed on a copy), `rows` the 8-byte rows `DS:D7BA` points at, `rec` the record the far pointer argument names, `script` {stub: [answers]} for what the routine calls and the model does not
compute: `0AB9:6DC0()`, `20F5(w, rec)` (the low byte), `19A0()` (a word), `1ECC(rec)` (a signed byte), `2625(w, k, rec)`, `1BD6(0xE, rec)` (the low byte), `1DB7(b)`, `1998:084B(w)` (a signed byte), `1998:0B3F(DS:CF46)` (a word),
`24BC:0D1C(3)`, `24BC:0D3F()` (a signed byte) and `24BC:0D01(n)` (the draw inside `232A:076D`). `26C9:0A2A` (the 32-bit product) runs as the machine code does. It returns (the calls made in order, ds).
"""
DS_SEG = 0x2864
REC_SEG, REC_OFF = 0x4E00, 0x0010              # the harness's record (the far pointer passed to the callees)
RECORDS, RECORD = 0xCCEF, 0x19                 # the player's 25-byte record at DS:CCEF + 0x19 i
MARK_AT, OWNER_AT, STATE_AT = 0, 0xE, 0x13     # its word +0 (the mark passed to 20F5 and 2625), its word +0xE (the row's number) and its byte +0x13 (set to 5)
FROZEN, LAST, HUMAN, MATCH_STATE = 0xD0A1, 0xD0A0, 0xD09F, 0xD0BB   # bytes: non-zero: only 6DC0; the last player; the human side; the match state
ROW, ROW_AT = 8, 6                             # the 8-byte rows; byte +6 of the player's row feeds a draw
SIGNED = 0xA338                                # DS:A338 + b: a signed-byte table (b a signed byte, or 0 / 1)
KEEPING, HOLDS = 0xCF54, 0xD1C8                # `CF54` is set at the end; `D1C8` picks the kind passed to 2625
KIND_HELD, KIND_FREE = 0xB, 6
PLACED, PUSH, STEP, SCALE = 0xCF46, 0xCF4D, 0xCF4F, 0xCF51       # DS:CF46 the placed record (a word), CF4D / CF4F signed words, CF51 an unsigned word
AFTER = 0xD0A6                                 # a word copied to the local [bp - 2]
LINE_A, LINE_B = 0xA22, 0xA24                  # DS:0A22 + b and DS:0A24 + b: the commentary numbers given to 1DB7
HALF, QUARTER, THIRD = 2, 4, 3
ABS_LIMIT, SWING, NEAR, FAR = 0x19, 8, 0x14, 0xA
LINE_LOST, LINE_KEPT, LINE_PLAIN, LINE_MATCH = 3, 0xA, 8, 9     # 1DB7 numbers; the match state 8 gives LINE_LOST, 7 gives LINE_MATCH
STATE_LOST, STATE_MATCH = 8, 7
MIN_SCALE = 2


def s8(b):
    return b - 256 if b >= 128 else b


def s16(w):
    return w - 0x10000 if w >= 0x8000 else w


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def put16(buf, at, v):
    buf[at & 0xFFFF], buf[(at + 1) & 0xFFFF] = v & 0xFF, (v >> 8) & 0xFF


def divide(value, by):
    """`idiv`: the quotient truncated toward zero."""
    return int(value / by)


def rule(name, args, ds, rows, rec, script):
    if name != '293A':
        raise ValueError(name)
    ds = bytearray(ds)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    def product(at):                           # `26C9:0A2A(signed word at `at`, unsigned word DS:CF51)`: the low byte of the product
        return (s16(u16(ds, at)) * u16(ds, SCALE)) & 0xFF

    i = args[0]
    if ds[FROZEN]:
        ask('6DC0')
        return calls, ds
    me = (RECORDS + RECORD * i) & 0xFFFF
    mark = u16(ds, me + MARK_AT)                  # the local word [bp - 2]; its high byte is the local byte [bp - 1] the routine adds to
    if ask('20F5', mark, DS_SEG, me) & 0xFF:
        return calls, ds
    mine = rec[7] == i
    if mine:
        scale = (ask('19A0') + 1) & 0xFFFF
        step = ask('1ECC', REC_SEG, REC_OFF) & 0xFF
        mark = (mark & 0xFF) | (((mark >> 8) + divide(s16((s8(step) * scale) & 0xFFFF), HALF)) & 0xFF) << 8
    elif abs(s8(mark >> 8)) < ABS_LIMIT:
        draw = ask('0D01', rows[u16(ds, me + OWNER_AT) * ROW + ROW_AT])
        step = ask('1ECC', REC_SEG, REC_OFF) & 0xFF
        mark = (mark & 0xFF) | (((mark >> 8) + divide(s16((s8(step) * draw) & 0xFFFF), QUARTER)) & 0xFF) << 8
    ds[(me + STATE_AT) & 0xFFFF] = 5
    ds[LAST] = i & 0xFF
    ask('2625', mark, KIND_HELD if ds[HOLDS] else KIND_FREE, REC_SEG, REC_OFF)
    second = u16(ds, AFTER)

    def adjust(word):                              # `add byte [bp - 1], product(STEP)` and `add byte [bp - 2], product(PUSH)`
        return (((word >> 8) + product(STEP)) & 0xFF) << 8 | ((word + product(PUSH)) & 0xFF)

    if mine and u16(ds, STEP) != 0 and ask('0D1C', 3) & 0xFF:
        if u16(ds, SCALE) > MIN_SCALE:
            put16(ds, SCALE, u16(ds, SCALE) // THIRD)
        put16(ds, PUSH, s8(ds[(SIGNED + s8(ask('0D3F') & 0xFF)) & 0xFFFF]))
        put16(ds, STEP, u16(ds, STEP) + s8(ds[(SIGNED + (1 if s16(u16(ds, STEP)) >= 1 else 0)) & 0xFFFF]))
        second = adjust(u16(ds, PLACED))
        if not ask('084B', second) & 0xFF and ask('1BD6', 0xE, REC_SEG, REC_OFF) & 0xFF:
            if abs(s8(second & 0xFF)) > SWING:
                put16(ds, PUSH, 0)
            else:
                put16(ds, STEP, u16(ds, STEP) + s8(ds[(SIGNED + (1 if s16(u16(ds, STEP)) < 0 else 0)) & 0xFFFF]))
        second = adjust(u16(ds, PLACED))
    far = ask('0B3F', DS_SEG, PLACED)
    ds[KEEPING] = 1 if far > NEAR or (ds[LAST] != ds[HUMAN] and ask('0B3F', DS_SEG, PLACED) > FAR and ask('0D3F') & 0xFF) else 0
    if ds[LAST] == 0:
        ask('1DB7', ds[(LINE_A + s8(ask('0D3F') & 0xFF)) & 0xFFFF])
    elif ds[LAST] == ds[HUMAN]:
        ask('1DB7', ds[(LINE_B + s8(ask('084B', second) & 0xFF)) & 0xFFFF])
    elif ds[MATCH_STATE] == STATE_LOST:
        ask('1DB7', LINE_LOST)
    elif ds[KEEPING]:
        ask('1DB7', LINE_KEPT)
    elif ds[MATCH_STATE] == STATE_MATCH:
        ask('1DB7', LINE_MATCH)
    else:
        ask('1DB7', LINE_PLAIN)
    return calls, ds
