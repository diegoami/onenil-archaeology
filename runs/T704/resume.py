# T704: RULE Q (agreed for this scripted run only) and RULE P together, put into the stopped run, and the stopped week played to its end. Run by go.py as a command,
# in the stopped process; a later stop of the same run takes it again.
import sys

import oracle
import team_selection as ts

tb, selections = sys.exc_info()[2], None
while tb:
    if 'selections' in tb.tb_frame.f_locals:
        selections = tb.tb_frame.f_locals['selections']
    tb = tb.tb_next
assert selections is not None, 'the policy receipts of the stopped week are not in the traceback'
original = main_frame.f_locals['play']


def rule_q(o, line):
    """PLAY GAME refused `too many goalkeepers`: the last man by place whose current position is 0 changes places with the first man of places 12 to 20 who can
    play and is no keeper, by the keys of the policy's exchange."""
    g = o.w.g
    keys = ["the loop's key for the line"]
    club = g.rd(0xDCBA + g.mem(g.far(0xD7D2) + 4, 1)[0] - 1, 1)

    def run():
        if not g.run(max_steps=400_000_000):
            raise RuntimeError('no key wait during RULE Q')
        return g.screen().text()

    def press(key):
        g.press(key)
        keys.append(key)
        return run()

    def squad():
        ids = ts.roster(g, club)
        values = ts.player_values(g, ids)
        return [[i, g.mem(g.far(0xD7BA) + 8 * i + 6, 1)[0] if i else None, bool(i) and ts.eligible(values[i])] for i in ids]

    def go(place):
        while ts.selected(g) != place:
            press('Down' if ts.selected(g) < place else 'Up')

    text = run()
    if 'PLAY GAME' not in text or 'has too many ' in text:
        raise RuntimeError('the line did not give the preparation screen')
    before = squad()
    keepers = [k for k in range(1, 12) if before[k - 1][0] and before[k - 1][1] == 0 and before[k - 1][2]]
    bench = [k for k in range(12, 21) if before[k - 1][2] and before[k - 1][1] != 0]
    if not bench:
        raise RuntimeError('RULE Q: no man of places 12 to 20 who can play and is no keeper')
    out_place, in_place = keepers[-1], bench[0]
    if 'FIRST TEAM' not in press('space'):
        raise RuntimeError('space did not open the squad page')
    go(out_place)
    if 'PUT HERE' not in press('Return'):
        raise RuntimeError('Return did not begin PUT HERE')
    go(in_place)
    if 'PUT HERE' in press('Return'):
        raise RuntimeError('Return did not complete the exchange')
    after = squad()
    eleven = [row[0] for row in after[:11]]        # the original orders the eleven anew after an exchange
    if before[in_place - 1][0] not in eleven or before[out_place - 1][0] in eleven:
        raise RuntimeError('the two men did not change places')
    if 'PLAY GAME' not in press('Escape'):
        raise RuntimeError('Escape did not return to the preparation screen')
    return {'rule': 'Q', 'out_place': out_place, 'in_place': in_place, 'out': before[out_place - 1][:2], 'in': before[in_place - 1][:2],
            'squad_before': before, 'squad_after': after, 'keys': keys}


def checked_play(max_screens, on_boundary=None, **kw):
    def boundary(week):
        on_boundary(week)
        g = o.w.g
        line = next((t.strip() for t in g.screen().text().splitlines() if 'has too many ' in t or 'has no goalkeeper' in t), None)
        if line is None or not g.scancodes:
            return
        if 'has no goalkeeper' in line or len(used) >= 6:
            raise RuntimeError(f'not covered by RULES P and Q: {line}')
        used.append(rule_q(o, line) if 'too many goalkeepers' in line else {'rule': 'P', **rule_p(o, line)})
    return original(max_screens=max_screens, on_boundary=boundary if on_boundary else None, **kw)


o.w.play = checked_play


def stop_on_input(week):
    for text in week.g.screen().text().splitlines():
        if any(m in text for m in oracle.NEEDS_INPUT):
            raise oracle.NeedsInput(text.strip())


while True:
    try:
        o.w.play(max_screens=oracle.MAX_KEY_WAITS, on_boundary=stop_on_input)
        break
    except oracle.NeedsInput as error:
        selections.append(ts.repair(o, str(error)))
image = o.image()
screens_seen = [e for e in o.w.events[mark:] if e['kind'] == 'screen']
info = {'week': image[oracle.WEEK], 'draws': o.w.draws - o.draws_before, 'key_waits': len(screens_seen), 'result': oracle.match.result(o.w.board) if o.w.board else None,
        'image_sha256': oracle.sha(image), 'team_selections': selections}
o.draws_before = o.w.draws
main_frame.f_locals['image'] = image
main_frame.f_locals['info'] = info
resume = True
