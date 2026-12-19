"""T345: the rule of four leaves of the match engine's lineup and condition code, `0AB9:6489`, `6549`, `67D0` and `6A7A` (a model, checked against the routines' machine code).

`rule(name, args, ds, rows15, teams, rec, scr_a, scr_b, script)`: `args` the words in the order pushed (`6489`: [side]; `6549`: [side, player]; `67D0`: [delta, flag] with the record implied; `6A7A`: [flag, slot]), `ds` the 64 KiB data
segment (changed on a copy), `rows15` the 15-byte rows `DS:D7BE` points at, `teams` the 0x3E-byte team records `DS:D7C2` points at, `rec` the record the far pointer of `67D0` names, `scr_a` and `scr_b` the screens
`DS:DD58` and `DD5C` point at, `script` {stub: [answers]} for what the routines call and the model does not compute: `1B55:0E7A`, `1B55:4F89`, `0AB9:1E9F`, `1CBB`, `232A:052F`, `1B55:0EE3`, `24BC:19A6`, `0C58`, `232A:099B`.
It returns (the value or None, the calls made in order, ds, rows15, scr_a).
"""
import hashlib

DS_SEG = 0x2864
CLUBS = 0xD6E4                                 # DS:D6E4 + 2 s: the club word of side s
COUNTS = 0xD0DA                                # DS:D0DA + 10 s: two counters of side s (and `+1`); `6549` raises the first
TEAM = 0x3E                                    # the team record's size (the first at -0x3E)
NEED, SHORT = 0xB, 3                           # `6489`: more than 0xB players of the 20 usable, and fewer than 3 in the counters
PLAYERS = 0x14                                 # the 20 places of a team record
ROW15, STATUS = 15, 0xB                        # the 15-byte rows; byte +0xB: the status bits
SET_BIT, CLEAR_BIT = 6, 5                      # `6549`: bit 6 - 1 is set, bit 5 - 1 is cleared
FORM, FORM_OWNER = 6, 0xE                      # `67D0`: row byte +6 (the form), the record's word +0xE (its player)
FORM_MIN, FORM_MAX, FORM_CAP = 1, 0xFF, 0x20   # the clamp of the form; the cap stored for the side
CAPS, CAP_SIDE = 0xD197, 0x14                  # DS:D197 + 0x14 a + b: the byte stored
WINDOW, WINDOW_SIZE = 0xF00, 0xA0              # `6A7A`: the screen window
MESSAGES = (0x2E06, 0x2E3C)                    # the two texts copied to the notice screen
DELAYS = 0xB14                                 # DS:0B14 + 2 flag: the word given to `24BC:19A6`
SCREEN_B = 0xDD5C                              # the screen the notice text is copied to
KEY = 0xDE8A                                   # `6A7A`: set to 1 when no key is waiting


def s8(b):
    return b - 256 if b >= 128 else b


def u16(buf, at):
    return buf[at] | buf[at + 1] << 8


def rule(name, args, ds, rows15, teams, rec, scr_a, scr_b, script):
    ds, rows15, scr_a = bytearray(ds), bytearray(rows15), bytearray(scr_a)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    value = None
    if name == '6489':
        side = s8(args[0] & 0xFF)
        club = u16(ds, CLUBS + 2 * side)
        total = ds[(COUNTS + 10 * side) & 0xFFFF] + ds[(COUNTS + 1 + 10 * side) & 0xFFFF]
        if ask('0E7A', club) & 0xFF:
            value = 1 if total < SHORT else 0
        else:
            usable = 0
            for k in range(1, PLAYERS + 1):
                if not ask('4F89', u16(teams, club * TEAM - TEAM + 2 * k - 2)) & 0xFF:
                    usable += 1
            value = 1 if usable > NEED and total < SHORT else 0
    elif name == '6549':
        side, player = args
        at = player * ROW15 + STATUS
        rows15[at] |= 1 << (SET_BIT - 1)
        rows15[at] &= ~(1 << (CLEAR_BIT - 1)) & 0xFF
        counter = (COUNTS + 10 * s8(side & 0xFF)) & 0xFFFF
        ds[counter] = (ds[counter] + 1) & 0xFF
    elif name == '67D0':
        delta, flag = args
        row = u16(rec, FORM_OWNER) * ROW15
        total = (s8(rows15[row + FORM]) + delta) & 0xFFFF
        form = FORM_MIN if total >= 0x8000 else min(max(total, FORM_MIN), FORM_MAX)
        rows15[row + FORM] = form
        if flag & 0xFF:
            who = ask('1E9F', 0x4E00, 0x10) & 0xFF
            side = s8(ask('1CBB', 0x4E00, 0x10) & 0xFF)
            ds[(CAPS + CAP_SIDE * side + who) & 0xFFFF] = min(s8(form), FORM_CAP) & 0xFF
    elif name == '6A7A':
        flag, slot = args
        if (flag & 0xFF) == 0:
            ask('052F', DS_SEG, MESSAGES[0], DS_SEG, SCREEN_B)
        else:
            ask('052F', DS_SEG, MESSAGES[1], DS_SEG, SCREEN_B)
            ask('0EE3', u16(ds, CLUBS + 2 * s8(slot & 0xFF)), 0x19, 1)
        window = bytes(scr_b[WINDOW:WINDOW + WINDOW_SIZE])
        saved = bytes(scr_a[WINDOW:WINDOW + WINDOW_SIZE])
        scr_a[WINDOW:WINDOW + WINDOW_SIZE] = window
        ask('19A6', u16(ds, DELAYS + 2 * s8(flag & 0xFF)), hashlib.sha256(window).hexdigest()[:16])
        if ask('0C58') & 0xFF:
            ask('099B')
        else:
            ds[KEY] = 1
        scr_a[WINDOW:WINDOW + WINDOW_SIZE] = saved
    else:
        raise ValueError(name)
    return value, calls, ds, bytes(rows15), bytes(scr_a)
