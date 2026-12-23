"""T640 (F635): the keys and cursors of the watched match's screens, as rules. `check.py` compares them with what the
machine code shows (`comparison_problems`); `tools/model_probe.py` mutates every comparison and number here.

A player is a dict `{'pos': current position, 'natural': position, 'fitness': the fitness byte, 'status': byte +0Bh of
the 15-byte row}`. Keys are the queue's codes."""

RETURN, ESC, UP, DOWN = 2, 1, 5, 6
YOUTH = ord('H')
OUT_BITS = 0x80 | 0x20 | 0x04 | 0x02               # suspended, sent off, substituted, bit 1
SENT_OFF = 0x20
ELEVEN = 11


def unavailable(player):
    """`1B55:4F89`: no player, no fitness (a signed byte below 1) or one of the four status bits."""
    return player is None or not 0 < player['fitness'] < 128 or bool(player['status'] & OUT_BITS)


def verdict(players, names):
    """`D29E` in play, one human side: None (the match goes on) or the message's words after the club's name."""
    fit = [p['pos'] for p in players[:ELEVEN] if p is not None and not unavailable(p)]
    keepers = fit.count(0)
    if keepers > 1:
        return ' has too many goalkeepers'
    if not keepers:
        return ' has no goalkeeper'
    for position, name in enumerate(names):
        if position and fit.count(position) > 3:
            return f' has too many {name}s'
    return None


def menu(keys, verdicts):
    """The team screen's menu in play: `(item, side)` at every key read, up to the read after the last key or the leaving
    key. Items 1 (the other side), 3 (play on); `verdicts` is `D29E`'s answer: a message keeps the screen."""
    item, side, out, waiting = 3, 1, [], False
    for key in list(keys) + [None]:
        out.append((item, side, waiting))
        if waiting:                              # any key closes the message
            waiting = False
            continue
        if key == DOWN:
            item = item % 4 + 1
        elif key == UP:
            item = (item - 2) % 4 + 1
        elif key == RETURN and item == 1:
            side = 1 - side
        elif key == ESC or key == RETURN:
            if verdicts is None:
                return out
            waiting = True
    return out


def legend(state):
    """Row 25 of the squad list in play, the words printed before the help."""
    if state['over']:
        return ''
    if remaining(state) == 0:
        return 'NO MORE SUBS'
    if state['offered']:
        return 'MAKE SUBSTITUTION'
    return 'CANCEL SUB REQUESTED' if state['requested'] else 'REQUEST SUBSTITION'


def remaining(state):
    """`1B55:4759`: the count the team screen prints and the list asks."""
    return state['mode'] + state['subs'] - state['used']


def rows_of(mode):
    """The list's last row, `1998:0B76`: the eleven, the bench (9, or 2 with the goalkeeper's place) and the mode."""
    return mode + (9, 2)[mode] + ELEVEN


def first_pick(state, squad, row):
    """A refusal, or None: the row is picked."""
    player = squad.get(row)
    if player is None:
        return 'There is no player here'
    if state['subs'] == 0 and player['pos']:
        return 'Your final substitute must be a goalkeeper'
    return None


def second_pick(squad, first, row, names):
    """The refusal of the pair, or None; `names` gives a row's name."""
    if (first <= ELEVEN) == (row <= ELEVEN):
        return 'Illegal substitution'
    on, off = max(first, row), min(first, row)
    coming = squad.get(on)
    if coming is None or not coming['natural']:
        for place in range(1, ELEVEN + 1):
            other = squad.get(place)
            if place != off and not unavailable(other) and not other['natural']:
                return 'You cannot have two goalkeepers on the pitch'
    if unavailable(coming):
        return f'{names.get(on, "")} cannot play'
    if squad[off]['status'] & SENT_OFF:
        return 'Nice try'
    return None


def substitute(state, squad, names, first, row):
    """The swap of the two rows and the count after it."""
    on, off = max(first, row), min(first, row)
    if not squad[on]['natural'] and state['mode'] and not state['used']:
        state['used'] = 1
    else:
        state['subs'] -= 1
    squad[on], squad[off] = squad[off], squad[on]
    names[on], names[off] = names[off], names[on]
    state['requested'] = 0


def squad_list(state, squad, names, keys):
    """The squad list in play: at every key read `(row, picked, first, row 25)`; `first` is None with nothing picked."""
    state, squad, names = dict(state), dict(squad), dict(names)
    row, first, message, out = 1, None, None, []
    for key in list(keys) + [None]:
        text = f'{message} : hit any key' if message else (None if first is not None else legend(state))
        out.append((row, int(first is not None), first, text))
        if message:
            message = None
        elif key == DOWN:
            row = row % rows_of(state['mode']) + 1
        elif key == UP:
            row = (row - 2) % rows_of(state['mode']) + 1
        elif key == ESC:
            if first is None:
                return out
            first = None
        elif key == YOUTH:
            message = 'Cannot hire youths after match has started'
        elif key == RETURN:
            if state['offered'] and remaining(state) > 0:
                if first is None:
                    message = first_pick(state, squad, row)
                    if message is None:
                        first = row
                else:
                    message = second_pick(squad, first, row, names)
                    if message is None:
                        substitute(state, squad, names, first, row)
                    first = None
            else:
                state['requested'] = int(not state['requested'] and remaining(state) > 0)
    return out


def order(unfit, keys):
    """The shoot-out's order screen: at every key read `(selection, picked)`; `unfit` is the set of places of the eleven
    that cannot take a kick. After a key moved the selection it steps off a place picked or unfit: downwards for the
    key 6, upwards otherwise. A pick queues a key 6 of the original's own, so the selection goes on to the next free
    place below. The screen ends when everyone fit has been picked."""
    goal, selection, picked, out = ELEVEN - len(unfit), 1, [], []

    def settle(at, step):
        while at in picked or at in unfit:
            at = (at - 1 + step) % ELEVEN + 1
        return at

    def down(at):
        return settle(at % ELEVEN + 1, 1)

    for key in list(keys) + [None]:
        out.append((selection, list(picked)))
        if key is None:
            break
        if key == DOWN:
            selection = down(selection)
            continue
        if key in (UP, 7):
            selection = (selection - 2) % ELEVEN + 1
        elif key == 8:
            selection = selection % ELEVEN + 1
        selection = settle(selection, -1)
        if key == RETURN:
            picked.append(selection)
            if len(picked) == goal:
                break
            selection = down(selection)
        elif key == ESC and picked:
            picked.pop()
    return out


def line(number, key):
    """The match view's line `78B7`: the words for the number at game byte +2, and the number after the key."""
    shown = 'turbo' if not number else f'{30 - number}'
    if key == 7 and number < 30:
        return shown, number + 1
    if key == 8 and number > 0:
        return shown, number - 1
    return shown, number
