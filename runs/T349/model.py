"""T349: the rule of the match engine's per-side substitution pass `0AB9:6B2F` (a model, checked against the routine's machine code).

`rule(name, args, ds, rows15, script)`: no arguments, `ds` the 64 KiB data segment (changed on a copy), `rows15` the 15-byte rows `DS:D7BE` points at, `script` {stub: [answers]} for what the routine calls and the model does not
compute: `1B55:0E7A(club)`, `1B55:4F89(player)`, `1B55:4759(side)` (a word), `232A:022E()`, `0AB9:6A7A(flag, side)` (the answer's low byte is left in `DS:DE8A`), `0AB9:D5D6(1)` and `0AB9:A94B(team, player, side, 0)`.
`24BC:0259(6, byte)` (bit 5) runs as the machine code does. It returns (the calls made in order, ds, rows15).
"""
TEAMS_SEG = 0x4900                             # the harness's segment for the team records (the far pointer passed to `A94B`)
SIDES = 2                                      # the two sides
CLUBS = 0xD6E4                                 # DS:D6E4 + 2 s: the club word of side s
FIRST = 0xD56                                  # DS:0D56 + s: the first of the side's 25-byte records (the records start at DS:CCEF)
RECORD, RECORDS, OWNER = 0x19, 0xCCEF, 0xE     # the records; the word +0xE names the player
PLAYER = 0xCCFD                                # DS:CCFD + 0x19 (FIRST + 1): the word +0xE of the record after the side's first
ROW15, STATUS, FORM = 15, 0xB, 8               # the 15-byte rows; byte +0xB: the status bits; byte +8: a signed byte
STATUS_BIT = 6                                 # `24BC:0259(6, byte)`: bit 5 (the player is out)
TEAM = 0x3E
COUNT, FATIGUE = 0xD0AE, 0xD0B4                # words: both added for the human side's offer
LOW_COUNT, HIGH_COUNT, BOUND = 1, 0x23, 0x5A    # the word DS:D0AE must be above 1 and below 0x23; 0x5A - it is the bound
TIRED = 0xD146                                 # DS:D146 + 0x28 s + 2 k: the words compared with the bound
PAIR = 0x28
HUMAN_SIDE = 0xD6E0                            # DS:D6E0 + s: a byte (non-zero: the pass stops at the first substitution)
OPEN, BUSY, KEY = 0xD6E2, 0xD0BA, 0xDE8A
PLACES = 0xB                                   # places 11 down to 1 of the side's records (the place 1 is never substituted)


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def rule(name, args, ds, rows15, script):
    if name != '6B2F':
        raise ValueError(name)
    ds = bytearray(ds)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    for side in range(SIDES):
        if ask('0E7A', u16(ds, CLUBS + 2 * side)) & 0xFF:
            player = u16(ds, PLAYER + RECORD * (ds[FIRST + side] + 1))
            answer = ask('4F89', player) & 0xFF
            if ds[OPEN]:
                if answer == 0:
                    if (u16(ds, COUNT) + u16(ds, FATIGUE)) & 0xFFFF == 0:
                        continue
                    if ask('4759', side) & 0xFFFF == 0:
                        continue
                if ask('4759', side) & 0xFFFF:
                    ds[BUSY] = 1
                ask('022E')
                ds[KEY] = ask('6A7A', answer, side, ds[BUSY]) & 0xFF
                if not (ds[KEY] == 1 and answer == 0):
                    ask('D5D6', 1)
                ds[BUSY] = 0
            continue
        if ask('4759', side) & 0xFFFF == 0:
            continue
        for place in range(PLACES, 1, -1):                                 # places 11 ... 2: the tests of the routine need a place above 1
            record = (RECORDS + RECORD * (ds[FIRST + side] + place)) & 0xFFFF
            row = u16(ds, record + OWNER) * ROW15
            if not (rows15[row + STATUS] >> (STATUS_BIT - 1)) & 1:
                if 0 < rows15[row + FORM] < 0x80 and LOW_COUNT < u16(ds, COUNT) < HIGH_COUNT:
                    bound = BOUND - u16(ds, COUNT)
                    tired = u16(ds, TIRED + PAIR * side + 2 * place)
                    if tired >= 0x8000 or tired < bound:                # a signed word: a negative one is below the (positive) bound
                        club = u16(ds, CLUBS + 2 * side)
                        ask('A94B', TEAMS_SEG, (club * TEAM - TEAM) & 0xFFFF, ds[record + 7], side, 0)
                        if ds[HUMAN_SIDE + side] == 0:
                            break                                       # the pass for this side ends after one substitution
    return calls, ds, bytes(rows15)
