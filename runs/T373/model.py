"""T373: the rule of the match engine's match-phase set-up and turn loop `0AB9:8434` (a model, checked against the routine's machine code).

`rule(name, args, ds, map_a, map_b, table2, script)`: no arguments, `ds` the 64 KiB data segment (changed on a copy), `map_a` and `map_b` the two pitch maps `DS:D08A` and `D092` point at, `table2` the table `DS:D7D2` points at (its byte +2 is
read and written), `script` {stub: [answers]} for what the routine calls and the model does not compute: `0AB9:1C7E(w)`, `1E14(w)`, `1B55:0E7A(w)` (the low byte), the nested `7EF0(link)`, `8256(link)` and `8354(link)` (its answer is
written to the two counters `DS:D0C4`, `D0C5`: the original's routine changes them), `DA41()` and `24BC:0702(cs:8422)`. `24BC:0222` (a fill of the routine's locals) and `26C9:0A12` (the block move) run as the machine code does.
The routine's other locals (the first byte of each pair, the turn count at `bp - 2`) are read only by its nested callees, which are stubs here. The byte `DS:D0AD` is 0 or 1 (the turn indexes the locals). It returns (the calls made in
order, ds, map_a, table2).
"""
CS_SEG, MESSAGE = 0x0AB9, 0x8422               # `24BC:0702` is given the far pointer (cs, 8422)
CLOCK, CLOCK_LIMIT, CLOCK_MIN = 2, 0x1E, 2     # table byte +2: raised up to 0x1E, at least 2; restored at the end
SCREEN, SKIP = 0xD1CB, 0x3D                    # DS:D1CB: non-zero: the message is shown; `1E14(0x3D)`
FROZEN, SAVED = 0xD074, 0xD075                 # DS:D074 := 0 at the start, := DS:D075 at the end
COUNTERS = 0xD0C4                              # DS:D0C4, D0C5: the two counters
CLUBS = 0xD6E4                                 # DS:D6E4 + 2 k: the club word of side k
FIRST_TURN = 0xD0AD                            # the side that begins (0 or 1)
GIVEN = 5                                      # the locals: 5 turns to each side (the routine also sets the other side's to 1 when the first side's reach 0: they are 1 by then, the sides alternate from the first)
COPY = 0xFA0                                   # the bytes copied from the background map to the drawn one


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def rule(name, args, ds, map_a, map_b, table2, script):
    if name != '8434':
        raise ValueError(name)
    ds, map_a, table2 = bytearray(ds), bytearray(map_a), bytearray(table2)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    saved = table2[CLOCK]
    if table2[CLOCK] < CLOCK_LIMIT:
        table2[CLOCK] += 1
    table2[CLOCK] = max(table2[CLOCK], CLOCK_MIN)
    ask('1C7E', 0, table2[CLOCK], ds[FROZEN])
    ask('1E14', SKIP, table2[CLOCK], ds[FROZEN])
    if ds[SCREEN]:
        ask('0702', CS_SEG, MESSAGE, table2[CLOCK], ds[FROZEN])
    ds[FROZEN] = 0
    ds[COUNTERS] = ds[COUNTERS + 1] = 0
    turns = [GIVEN, GIVEN]
    for side in range(2):
        ask('7EF0' if ask('0E7A', u16(ds, CLUBS + 2 * side), table2[CLOCK], ds[FROZEN]) & 0xFF else '8256', 'link')
    side = ds[FIRST_TURN]
    ask('DA41')
    map_a[:COPY] = map_b[:COPY]
    while ds[COUNTERS + 1] + turns[1] >= ds[COUNTERS] and ds[COUNTERS] + turns[0] >= ds[COUNTERS + 1]:
        answer = ask('8354', 'link', ds[COUNTERS], ds[COUNTERS + 1])
        ds[COUNTERS], ds[COUNTERS + 1] = answer & 0xFF, (answer >> 8) & 0xFF
        if turns[side] > 0:
            turns[side] -= 1
        side = 1 if side == 0 else 0
    table2[CLOCK] = saved
    ds[FROZEN] = ds[SAVED]
    return calls, ds, bytes(map_a), bytes(table2)
