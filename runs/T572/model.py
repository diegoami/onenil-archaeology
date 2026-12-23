"""T572: the row rule of the cup round lists, with the second-leg line that advances the caller's row (a model, checked against the machine code with `167D`, `18BB` and `12B1` run).

The pages' control (which ties, which boxes, the keys, the neutral venues) is T262's and T263's model, imported unchanged; only the round list `14E6` and the box `1746` are restated here, with
one row variable shared by the list and the second-leg line. What the match line and the second-leg line write is T544's model of `167D` and `18BB` (the latter adds 1 to the variable it is
given); the title is T219's model of `12B1`.

A state is T544's: {'ds', 'regions': {'cal', 'score', 'names', 'buf'}, 'segments'} (built by the checker)."""
import importlib.util
import sys
from array import array

ROOT = sys.modules['t572_oracle'].ROOT          # the checker loads the oracle first; `tools/model_probe.py` runs a mutant without `__file__`


def _fresh(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


T544, T219 = sys.modules['t572_t544_model'], sys.modules['t572_t219_check']          # loaded by the checker


def colour(club):
    return (club * 37 + 11) & 0xFF


def puts(calls):
    """T544's printer calls as the oracle's `put` events (the club's colour calls left out)."""
    return [('put', c[0], c[1] & 0xFF, c[2][1:], c[3], c[4]) for c in calls if c[0].startswith('232A')]


def line(state, events, club, week, row, column):
    """`1B55:167D`: the entry and what it writes. The colour is asked for the club, then for its opponent, each only when not 0."""
    events.append(('line', club, week, row, column))
    cal = state['regions']['cal']
    base = state['cal_off'] + 0xAE * club + 3 * week - 0xB1
    answers = [colour(c) for c in (club, cal[(base + 1) & 0xFFFF]) if c]
    _, calls, _ = T544.rule('167D', [club, week, row, column], state, {'1B55:0EA2': answers})
    events.extend(puts(calls))


def legs(state, events, club, week, flag, row, column):
    """`1B55:18BB` on the caller's row variable: it adds 1 to it and draws there; the new value is returned (the caller keeps using the variable)."""
    events.append(('second', club, week, flag, row, column))
    seg = state['segments']['buf']
    state['regions']['buf'][:] = array('H', [row]).tobytes()              # the caller's variable, at the offset 0 of its segment
    _, calls, out = T544.rule('18BB', [club, week, flag, seg, 0, column], state, {})
    events.extend(puts(calls))
    return array('H', bytes(out['regions']['buf'])).pop()                  # a little-endian word, as this machine's `H`


def title(events, kind, week, row, column):
    """`1B55:12B1` and `232A:041B`: the title in colour 7."""
    events.append(('label', kind, week))
    events.append(('put', '232A:041B', 7, T219.title(kind, week).encode('cp437'), row, column))


def first_page(state, which, args, order, calendar, keys):
    """`15E2(value, kind, flag)` ('a') or `1615(kind, flag)` ('b') with the corrected round list."""
    first = _fresh('t572_t262_model', 'runs/T262/model.py')

    def round_list(week, flag, kind, order_, calendar_):
        events = [('clear', 0, 1, 80, 1, 24)]
        title(events, kind, week, 2, 1)
        row, column = first.FIRST_ROW, first.FIRST_COLUMN
        for club in order_:
            entry = calendar_.get((club, week))
            if entry and entry[1] != 0 and entry[2] & 0xF == first.HOME and entry[0] == kind:
                row += 1
                if row > first.LAST_ROW:
                    row, column = 6, first.SECOND_COLUMN
                line(state, events, club, week, row, column)
                if flag:
                    row = legs(state, events, club, week, flag, row, column)        # the next tie starts on the row after the second-leg line
        events.append(('copy',))
        return events

    first.round_list = round_list
    page = first.first_page_a if which == 'a' else first.first_page_b
    return page(*args, order, calendar, keys)


def second_page(state, kind, flag, order, calendar, week, flag_02d6, groups, keys):
    """`1B31(kind, flag)` with the corrected box; returns (events, calendar afterwards)."""
    second = _fresh('t572_t263_model', 'runs/T263/model.py')
    group_lines = second.group

    def box(s, kind_, week_, leg, row, column, events):
        listed = False
        counter = row
        for club in s['order']:
            entry = s['calendar'].get((club, week_))
            if not entry or entry[1] == 0 or entry[0] != kind_ or second.nibble(entry) == 0:
                continue
            listed = True
            counter += 1
            line(state, events, club, week_, counter, column)
            if leg:
                counter = legs(state, events, club, week_, leg, counter, column)
            if second.nibble(entry) == 2:
                opponent = s['calendar'].get((entry[1], week_))
                if opponent:
                    s['calendar'][(entry[1], week_)] = (opponent[0], opponent[1], opponent[2] & 0xF0)
        for club in s['order']:
            entry = s['calendar'].get((club, week_))
            if second.nibble(entry) == 2:
                key = (entry[1], week_)
                old = s['calendar'].get(key)
                s['calendar'][key] = (old[0], old[1], (old[2] & 0xF0) + 2) if old else (0, 0, 2)
        if listed and (kind_ != 6 or week_ in (0x14, 0x39)):
            title(events, kind_, week_, (row - 1) & 0xFF, (column - 0x12) & 0xFF)

    def group(s, g, events):
        found = []
        group_lines(s, g, found)
        for _, club, week_, row, column in found:
            line(state, events, club, week_, row, column)

    second.box, second.group = box, group
    return second.second_page(kind, flag, order, calendar, week, flag_02d6, groups, keys)
