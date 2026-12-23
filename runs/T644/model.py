"""T644 (F639): the rules of the tactics screen's keys and of the keys that open it, as read from the listings.

The screen (`0AB9:966F`) with its chooser (`232A:0F8B`, `0EC4`, `0E60`, the stepper `24BC:048C`) and toggle
(`232A:0144`); the team screen's and the main menu's tests (`D842-D8C6`, `1CBC-1CED`); the screen print
(`232A:0869`, `06E5`, `24BC:126D`). `runs/T644/check.py` compares every rule with the machine code."""

ESC, RETURN = 1, 2
UP, DOWN = (5, 7), (6, 8)                       # up and left, down and right
FIRST, LAST = (9, 11), (10, 12)                 # Home and PageUp, End and PageDown
ROWS = 8
TOP_LINE = 15                                   # the screen line of row n is 15 + n
# the eight tactics, the text for the bit 0 and for the bit 1 (F225)
TEXTS = (('stay back', 'push forward'), ('keep the ball', 'pass quickly'), ('short passes', 'long passes'),
         ('avoid injury', 'go in hard'), ('half pitch', 'full pitch'), ('sag back to box', 'stand ground'),
         ('play safe', 'offside trap'), ('zonal', 'man to man'))
ITEM_TACTICS = 4                                # the team screen's `Change tactics`
# the main screen's view `DS:0D90` once the tactics screen has drawn its panel (`1B55:3323`)
VIEW_AFTER = 3


def key(row, byte, code):
    """One key on the tactics screen: (the row, the club's byte +39h, whether the screen ends)."""
    if code == ESC:
        return row, byte, True
    if code == RETURN:
        byte ^= 1 << (row - 1)
    elif code in UP:
        row = ROWS if row == 1 else row - 1
    elif code in DOWN:
        row = 1 if row == ROWS else row + 1
    elif code in FIRST:
        row = 1
    elif code in LAST:
        row = ROWS
    return row, byte, False


def shown(row, byte):
    """What the screen shows: the highlighted line and the eight texts."""
    return TOP_LINE + row, tuple(TEXTS[k][byte >> k & 1] for k in range(ROWS))


def is_t(code):
    return code in (ord('T'), ord('t'))


def opened_by_team(keys, playing, humans, clubs):
    """The team screen from its third item: which keys open the tactics screen, and of which club.

    `humans`: (whether the manager's side has a person, whether the other side has); `clubs`: their numbers. Only the
    keys the states use: up and down, Return on the first item (the other side) and on the fourth, `T`, and Esc, which
    leaves the team screen in play only; inside the tactics screen only Esc ends it. Returns the (keys given when it
    opens, the club) pairs and the number of keys left over."""
    item, side, out, inside = 3, 0, [], False
    for given, code in enumerate(keys, start=1):
        if inside:
            inside = code != ESC
            continue
        if code == ESC and playing:
            return out, len(keys) - given
        if code in UP:
            item = 4 if item == 1 else item - 1
        elif code in DOWN:
            item = 1 if item == 4 else item + 1
        elif is_t(code) or (code == RETURN and item == ITEM_TACTICS):
            if humans[side]:
                out.append((given, clubs[side]))
                inside = True
        elif code == RETURN and item == 1:
            side = 1 - side
    return out, 0


def opened_by_menu(keys, club):
    """The main menu: `T` opens the manager's club's tactics; without a club it does nothing."""
    out, inside = [], False
    for given, code in enumerate(keys, start=1):
        if inside:
            inside = code != ESC
        elif is_t(code) and club:
            out.append((given, club))
            inside = True
    return out


def printer(status):
    """The printer's status byte as `24BC:126D` reads it: 'not ready', 'error' or 'ready'."""
    if not status & 0x80 or status & 0x40 or status & 0x20:
        return 'not ready'
    return 'error' if status & 0x08 else 'ready'


QUESTION = 'Do you want to print out this screen? (Y/N)'
NOT_READY = 'ERROR: printer not ready'
IO_ERROR = 'ERROR: printer off line'
FAILED = "something's up with the printer"


# the keys the question takes (the set `DS:A2CA`): Esc, `N`, `n`, `Y`, `y`; every other key is passed over
ANSWERS = (ESC, ord('N'), ord('n'), ord('Y'), ord('y'))


def screen_print(status, keys, write_fails):
    """The screen print after its key, fed `keys`: (the message row 25 shows at each key it reads, whether the screen is
    sent to the printer). A message takes any key; the question waits for one of `ANSWERS`."""
    state = printer(status)
    if state == 'not ready':
        return [NOT_READY], False
    if state == 'error':
        return [IO_ERROR], False
    taken = next(n for n, code in enumerate(keys, start=1) if code in ANSWERS)
    said = [QUESTION] * taken
    if keys[taken - 1] not in (ord('Y'), ord('y')):
        return said, False
    return (said + [FAILED], False) if write_fails else (said, True)
