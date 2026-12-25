#!/usr/bin/env python3
"""T703 (F696): the week played with the youth hired before the match, in full: ways.py's first case again, from step 088's image loaded anew.

    python3 runs/T703/youth.py

Writes `runs/T703/youth-r0001.json` (never overwritten): the draws from the call's start at every key, the squad list's bar
(`DS:037E`) when `H` came, the youth's rows and the wage his page shows, what the loop met after the match, and the end. Numbers,
keys and digests only. Needs the private cache."""
import json
import re

from ways import CASES, HERE, IMAGE, cfg, oracle, sha, ts

KEYS = CASES['hire, into the eleven, PLAY GAME']
YOUTH = 3593


def rows(g):
    return {'p8': list(g.mem(g.far(0xD7BA) + 8 * YOUTH, 8)), 'p15': list(g.mem(g.far(0xD7BE) + 15 * YOUTH, 15))}


def lists(g, club):
    manager = g.mem(g.far(0xD7D2) + 4, 1)[0]
    second = [g.word_at(g.far(0xD7D2) + 0x28 * manager + 0x30 + 2 * k) for k in range(20)]
    first = ts.roster(g, club)
    return {'squad_places': [n for n, i in enumerate(first, 1) if i == YOUTH], 'second_list_places': [n for n, i in enumerate(second, 1) if i == YOUTH]}


def load():
    o = oracle.Oracle(IMAGE.read_bytes())
    g = o.w.g
    g.code_hook('24BC:19A6', lambda g: g.put(g.reg('ss') * 16 + ((g.reg('sp') + 4) & 0xFFFF), b'\0\0'))
    cfg.set_watch(o, 0)
    try:
        o.week()
        raise SystemExit('PLAY GAME was not refused')
    except oracle.NeedsInput:
        pass
    assert g.run(max_steps=400_000_000)
    return o, g


def press(g, key):
    g.press(key)
    assert g.run(max_steps=400_000_000), key
    return g.screen().text()


def wage():
    """A second load: hire, then the youth's page from the second list; the number its `Wage` shows."""
    o, g = load()
    for key in KEYS[:6]:
        press(g, key)
    for key in ['space', 'Insert']:
        text = press(g, key)
        found = re.search(r'Wage\s+([\d,]+)', text)
        if found:
            return {'keys_after_the_hire': ['space'] if key == 'space' else ['space', 'Insert'], 'wage': int(found[1].replace(',', ''))}
    return None


def play():
    o, g = load()
    out = {'from': 'the image of step 088, loaded anew into the start state', 'from_image_sha256': sha(IMAGE.read_bytes()),
           'draws_to_the_refusal': o.w.draws, 'keys': []}
    club = g.rd(0xDCBA, 1)
    for key in KEYS:
        if key == 'h':
            out['bar_037E_at_H'] = g.rd(0x037E, 1)
        press(g, key)
        out['keys'].append([key, o.w.draws, g.rd(0x037E, 1)])
        if len(out['keys']) == 6:
            out['youth_hired'] = {**rows(g), **lists(g, club)}
    texts, send, mark = {}, g.press, len(o.w.events)

    def pressed(*keys):
        texts[o.w.screen_i - 1] = g.screen().text()
        return send(*keys)
    g.press = pressed
    o.w.started, o.w.finished, o.w.screen_i = True, False, 0
    o.w.play(max_screens=600)
    words = ('TRIAL PERIOD', '(y/n)', '(Y/N)', 'PLAYER CONTRACT', 'wage', 'Wage')
    out['after_the_match'] = [[e['i'], e['draws'], e.get('action'), [w for w in words if w in texts.get(e['i'], '')]]
                              for e in o.w.events[mark:] if e['kind'] == 'screen']
    image = o.image()
    board = __import__('match').result(o.w.board)
    out['end'] = {'menu_reached': o.w.finished, 'week': image[144042], 'season': image[144043], 'draws': o.w.draws,
                  'image_sha256': sha(image), 'goals': board['goals'], 'board_digest': board['board_digest'], 'youth': {**rows(g), **lists(g, club)}}
    return out


if __name__ == '__main__':
    record = {**play(), 'youth_page': wage()}
    with open(HERE / 'youth-r0001.json', 'x') as out:
        out.write(json.dumps(record, separators=(',', ':')) + '\n')
    print(json.dumps(record, separators=(',', ':')))
