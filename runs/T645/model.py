"""T645 (F640): the captain and set-piece screens' keys, cursor and timed delay, as rules. `check.py` compares them with
what the machine code does (`comparison_problems`); `tools/model_probe.py` mutates every comparison and number here.

A place is 1 to 11, the player's row in the eleven; 0 is nobody. `fit` holds the places of the eleven that can play.
Keys are the queue's codes. An event is `(ticks, key)`, a key that comes after that many ticks of the timed delay, or a
bare key, given to a wait that does not end by itself."""

RETURN, ESC, INS, SPACE, PRINT = 2, 1, 13, 0x20, 0xCD
UP, DOWN, TOP, BOTTOM = (5, 7), (6, 8), (9, 11), (10, 12)
COMPUTER = (ord('C'), ord('c'))
NO = (ESC, ord('n'), ord('N'))             # the answers that close the print question without printing
CAPTAIN = 1
ELEVEN = 11
UNIT = 18                                   # `19A6(n)`: n times 18 times `DS:E0DA`, which is 1
WAIT = 10                                   # `B6BD` asks for `19A6(10)`


def ends_after(wait=WAIT):
    """The number of ticks after which an unanswered delay ends: the first beyond `wait * 18`."""
    return wait * UNIT + 1


def opening(holder, fit, computer):
    """The player the screen opens on and the answer it holds: `(selection, answer)`."""
    chosen = holder if holder in fit else computer
    if chosen in fit:
        return chosen, chosen
    return 1, 0


def move(selection, key):
    if key in UP:
        return selection - 1 or ELEVEN
    if key in DOWN:
        return selection % ELEVEN + 1
    if key in TOP:
        return 1
    if key in BOTTOM:
        return ELEVEN
    return selection


def session(duty, holder, fit, computer, events):
    """What is seen and what the screen ends with: `(shots, place)`; a shot is `(kind, selection, panel, key, ticks)`."""
    selection, answer = opening(holder, fit, computer)
    panel = 0 if duty == CAPTAIN else 1
    events, shots = list(events), []
    while True:
        if not events or events[0][0] > ends_after():
            shots.append(('delay', selection, panel, None, ends_after()))
            return shots, answer
        ticks, key = events.pop(0)
        shots.append(('delay', selection, panel, key, ticks))
        if key == ESC:
            return shots, answer
        if key == RETURN:
            return shots, selection if selection in fit else answer
        if key in COMPUTER:
            return shots, computer
        if key == INS:
            panel = 1 - panel
        elif key == SPACE and duty != CAPTAIN:
            second = events.pop(0)
            shots.append(('wait', selection, panel, second, None))
            selection = move(selection, second)
        elif key == PRINT:                  # the print question stays until it is answered
            second = None
            while second not in NO:
                second = events.pop(0)
                shots.append(('wait', selection, panel, second, None))
        else:
            selection = move(selection, key)


def asked(playing, auto, sides):
    """The sides (0, then 1) whose captain screen `1539` opens: `sides` are `(human, captain's place, fit)`."""
    out = []
    for side, (human, captain, fit) in enumerate(sides):
        if human and playing and captain not in fit and not auto:
            out.append(side)
    return out


def set_piece(human, auto):
    """Whether `5902`, at a corner, penalty, free kick or goal kick, opens the taker's screen."""
    return bool(human) and not auto
