"""T341: the rule of the match engine's substitution-swap check `0AB9:C866` (a model, checked against the routine's machine code).

`rule(name, ds, rows, rows15, teams, table2, lst, frame, script)`: `ds` the 64 KiB data segment (changed on a copy), `rows` the 8-byte rows `DS:D7BA` points at, `rows15` the 15-byte rows `DS:D7BE` points at, `teams` the 0x3E-byte team records
`DS:D7C2` points at, `table2` the table `DS:D7D2` points at, `lst` the list of words the parent's `bp - 8` points at, `frame` the parent's frame window (0x10 bytes below its `bp`, 8 above), `script` {stub: [answers]} for what the routine
calls and the model does not compute: `232A:0098` (the message and its key wait: the low byte of the answer), `1B55:4F89`, `1B55:44DC` (the strings written) and the recorded `0AB9:AEB8`. It returns (the calls made in order, ds, lst, frame).
"""
LOW = 0x10                                     # the frame window: the parent's `bp` is at byte 0x10
SIDE, HELD, STATE = -0x10, -0xC, -0xA          # the parent's locals: the side (a signed byte), the first click's place, the state (0: waiting for the first click)
CURRENT = 0x37E                                # DS:037E: the place clicked now (a byte)
SIDES = 0xD6E0                                 # DS:D6E0 + side: a byte (non-zero: the first click is refused)
ROWS_FLAG = 6                                  # row byte +6 of the clicked player: non-zero: the player is out (the first click's second refusal)
ROW_OUT = 7                                    # row byte +7: non-zero: the player cannot play (the checks of the second click)
SPLIT = 12                                     # places below 12 are the first team, the others the substitutes
TABLE, TEAM_CLUB, CLUBS = 4, 0xDCB9, 0x3E      # `DS:D7D2` byte +4 names the human side; `DS:DCB9 + it` the club; the team records are 0x3E bytes (the first at -0x3E)
SQUAD = 11                                     # the first team's eleven places
BIT = 6                                        # `24BC:0259(6, byte)` = bit 5 of row15 byte +0xB
ROW15, ROW15_AT = 15, 0xB
SWAP_WORDS, SWAP_BYTES = 0xD146, 0xD197        # the side's tables swapped: 0x28 bytes (words) and 0x14 bytes a side
PAIR, SINGLE = 0x28, 0x14
FIRST_ROW = 0xD56                              # DS:0D56 + side: the first row of the side
RESET = 0xD6E2
NOTICES = (0xC7CB, 0xC7E3, 0xC80E, 0xC823, 0xC85D)    # the constant messages (code segment offsets)
PLAYER_NOTICE = 0xC850                         # ` cannot play`, put after the name


def s8(b):
    return b - 256 if b >= 128 else b


def u16(buf, at):
    return buf[at] | buf[at + 1] << 8


def rule(name, ds, rows, rows15, teams, table2, lst, frame, script):
    if name != 'C866':
        raise ValueError(name)
    ds, frame, lst = bytearray(ds), bytearray(frame), bytearray(lst)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    def swap(first, second, count):            # `24BC:0203`: the two runs of bytes exchange (in the data segment or in the list)
        for i in range(count):
            a, b = (first + i) & 0xFFFF, (second + i) & 0xFFFF
            ds[a], ds[b] = ds[b], ds[a]

    def done():
        return calls, ds, bytes(lst), bytes(frame)

    current = ds[CURRENT]
    if frame[LOW + STATE] == 0:
        who = u16(lst, 2 * current - 2)
        if ask('0098', ('cs', NOTICES[0]), 1 if who == 0 else 0) & 0xFF:
            return done()
        refused = ds[(SIDES + s8(frame[LOW + SIDE])) & 0xFFFF] != 0 or rows[who * 8 + ROWS_FLAG] == 0
        if ask('0098', ('cs', NOTICES[1]), 0 if refused else 1) & 0xFF:
            return done()
        frame[LOW + HELD] = current
        frame[LOW + STATE] = 1
        return done()
    held = frame[LOW + HELD]
    frame[LOW + STATE] = 0
    if ask('0098', ('cs', NOTICES[2]), 1 if (held < SPLIT) == (current < SPLIT) else 0) & 0xFF:
        return done()
    high, low = max(held, current), min(held, current)
    base = ds[(TEAM_CLUB + table2[TABLE]) & 0xFFFF] * CLUBS - CLUBS
    if rows[u16(teams, base + 2 * high - 2) * 8 + ROW_OUT] == 0:
        for k in range(1, SQUAD + 1):
            if k == low:
                continue
            player = u16(teams, base + 2 * k - 2)
            ok = not ask('4F89', player) & 0xFF and rows[player * 8 + ROW_OUT] == 0
            if ask('0098', ('cs', NOTICES[3]), 1 if ok else 0) & 0xFF:
                return done()
    mover = u16(lst, 2 * high - 2)
    flag = ask('4F89', mover)
    answers = queue.get('44DC', [])
    text = bytes(answers.pop(0)) if answers else b'\0'
    calls.append(('44DC', 'buf', mover))
    if ask('0098', ('name+cs', text[1:1 + text[0]], PLAYER_NOTICE), flag & 0xFF) & 0xFF:
        return done()
    if ask('0098', ('cs', NOTICES[4]), (rows15[u16(lst, 2 * low - 2) * ROW15 + ROW15_AT] >> (BIT - 1)) & 1) & 0xFF:
        return done()
    for i in range(2):                          # the two places of the list exchange
        lst[2 * current - 2 + i], lst[2 * held - 2 + i] = lst[2 * held - 2 + i], lst[2 * current - 2 + i]
    side = s8(frame[LOW + SIDE])
    swap(SWAP_WORDS + PAIR * side + 2 * current, SWAP_WORDS + PAIR * side + 2 * held, 2)
    swap(SWAP_BYTES + SINGLE * side + current, SWAP_BYTES + SINGLE * side + held, 1)
    calls.append(('AEB8', frame[LOW + SIDE], (ds[(FIRST_ROW + side) & 0xFFFF] + low) & 0xFFFF, high))
    ds[RESET] = 0
    return done()
