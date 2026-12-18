"""T289: the rule of the match engine's event helpers and set-up leaves `0AB9:1A18`, `1D89`, `1DB7`, `1DE2`, `1E28`, `2CB4`, `1D3A`, `1C1E`, `577F`, `4B14`, `5267` (a model, checked against the routines' machine code).

A routine is `rule(name, args, rec, ds, rows, teams, script)`: `args` the words the routine takes besides the far pointer, in the order pushed (`577F`: [side, k]; `1E28`: [code]; the others [x] or none), `rec` the bytes of
the record the far pointer names (`1E28`, `4B14`), `ds` the 64 KiB data segment (changed on a copy), `rows` the rows `DS:D7BA` points at (not read), `teams` the team records `DS:D7C2` points at, `script` {stub: [answers]}
for what the routines call and the model does not compute: `1B55:4F89(w)`, `0AB9:0F94(...)`, `21D7()`, `293A(rec, w)`, `4F95()`. It returns (the value, the calls made in order, rec, ds); the value is the result of
`1D89`, `1C1E` and `577F`, None for the others.
"""
ACTORS, STRIDE = 0xCCEF, 25
ACTOR, SECONDARY = 0xD09F, 0xD0A0
SIDE_SPLIT = 12
SLOT = (11, 0)                               # DS:0D56, 0D57
TEAM_WORDS = 0xD6E4                          # DS:D6E4 + 2 side: the team number of a side
TEAM_SIZE = 0x3E                             # a team record: 62 bytes; the players' words from +0 (11 of them, numbered 1 ...)
PLAYER_WORDS = 0xCF5C                        # DS:CF5C + 10 side + 2 k: the player number a slot holds (F263)
TAKERS = 0xD0A4                              # DS:D0A4 + side: the taker
COUNTERS = 0xD0D6                            # DS:D0D6 + 10 x: the counters `2CB4` raises
TILE_WORD = 0xCF5A
RESET_FLAG = 0xD0BC
SCENE_BYTE = 0x13                            # the byte `+0x13` of a scene record
PLAYERS = 22
SET_CODE = 6                                 # `5267`: the byte `+0x13` of a player on the actor's side that is not a goalkeeper
SEARCHED = 12                                # `577F`: the slots 1 ... 11
FACING_TILES = (0xEAE, 0xEAF)                # `1A18`: the tile word by the flag
NEW_PHASE = 0x20                             # `4B14`: the id `1DB7` is given
MAX_LOOPS = 60


def s8(v):
    v &= 0xFF
    return v - 256 if v >= 128 else v


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v >= 0x8000 else v


def w16(b, offset):
    return b[offset & 0xFFFF] + 256 * b[(offset + 1) & 0xFFFF]


def put16(b, offset, v):
    b[offset & 0xFFFF] = v & 0xFF
    b[(offset + 1) & 0xFFFF] = (v >> 8) & 0xFF


def rule(name, args, rec, ds, rows, teams, script):
    rec, ds = bytearray(rec), bytearray(ds)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    def at(i):                                # the record of the scene index i: its offset in the data segment
        return (ACTORS + STRIDE * i) & 0xFFFF

    def byte(i, field):
        return ds[(at(i) + field) & 0xFFFF]

    def side_of_actor():                      # `1CD6()`
        return 1 if ds[ACTOR] < SIDE_SPLIT else 0

    def slot(index):                          # `1E9F(record)`: the scene index less 11 above 11
        b = byte(index, 7)
        return (b - 11) & 0xFF if b > 11 else b

    def secondary():                          # `1D89()`
        return slot(ds[SECONDARY]) if ds[SECONDARY] > 0 else 0

    def event(code, a, b, c):                 # `0F94(...)`: the words pushed, the last first
        ask('0F94', code & 0xFF, a & 0xFF, b & 0xFF, c & 0xFF)

    def goal_helper(code):                    # `1DB7(code)`
        event(code, secondary(), slot(ds[ACTOR]), side_of_actor())

    def agree(index):                         # `1E4E(record)`: the record is on the actor's side
        return (1 if byte(index, 7) < SIDE_SPLIT else 0) == side_of_actor()

    value = None
    if name == '1A18':
        put16(ds, TILE_WORD, FACING_TILES[1] if args[0] & 0xFF else FACING_TILES[0])
        ds[RESET_FLAG] = 1
    elif name == '1D89':
        value = secondary()
    elif name == '1DB7':
        goal_helper(args[0])
    elif name == '1DE2':
        event(args[0], slot(ds[ACTOR]), secondary(), 0 if ds[SECONDARY] >= SIDE_SPLIT else 1)
    elif name == '1E28':
        event(args[0], 0, (rec[7] - 11) & 0xFF if rec[7] > 11 else rec[7], 1 if rec[7] < SIDE_SPLIT else 0)
    elif name == '2CB4':
        if ds[0xD0B9] == 0:
            ds[(s8(args[0]) * 10 + COUNTERS) & 0xFFFF] = (ds[(s8(args[0]) * 10 + COUNTERS) & 0xFFFF] + 1) & 0xFF
    elif name == '1D3A':
        if ds[ACTOR] > 0:
            for _ in range(MAX_LOOPS):
                if not ask('4F89', w16(ds, at(ds[ACTOR]) + 0xE)) & 0xFF:
                    break
                side = side_of_actor()
                low, high = SLOT[side] + 2, SLOT[side] + 0xB
                v = ds[ACTOR]
                ds[ACTOR] = (v + 1 if s16(v + 1) <= high else v - high + low) & 0xFF
    elif name == '1C1E':
        count = 0
        for i in range(1, PLAYERS + 1):
            if byte(i, SCENE_BYTE) == args[0] & 0xFF or ds[ACTOR] == i or ds[SECONDARY] == i or ask('4F89', w16(ds, at(i) + 0xE)) & 0xFF:
                count += 1
        value = 1 if count == PLAYERS else 0
    elif name == '577F':
        side, k = s8(args[0]), args[1]
        base = (w16(ds, TEAM_WORDS + 2 * side) * TEAM_SIZE - TEAM_SIZE) & 0xFFFF
        wanted = w16(ds, PLAYER_WORDS + 10 * side + 2 * k)
        i = 1
        while i < SEARCHED and w16(teams, base + 2 * i - 2) != wanted:
            i += 1
        value = i
    elif name == '4B14':
        ds[ACTOR] = rec[7]                    # `6F6E(rec)` (F278)
        put16(ds, 0xCF51, 0)
        ds[SECONDARY] = 0
        ds[0xCF53] = 0
        ds[0xCF54] = 0
        ds[0xD0BB] = 0
        goal_helper(NEW_PHASE)
        ask('21D7')
        ds[0xD1C8] = 1
        ask('293A', 'rec', ds[(TAKERS + side_of_actor()) & 0xFFFF])
        ds[0xD1C8] = 0
    elif name == '5267':
        for i in range(1, PLAYERS + 1):
            ds[(at(i) + SCENE_BYTE) & 0xFFFF] = SET_CODE if agree(i) and i not in (1, 12) else 0
        ask('4F95')
    else:
        raise ValueError(name)
    return value, calls, bytes(rec), ds
