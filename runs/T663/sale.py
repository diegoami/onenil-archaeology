#!/usr/bin/env python3
"""T663: a sale from the human's side. List a player of the squad (space, Down to him, s, y, Return, Esc), play weeks until a club offers for him, answer the offer's box
with y or n (declared: the week loop's own answer to a (Y/N) box is n), finish that week and play one more.

    python3 runs/T663/sale.py --run [--max-weeks 25]     private output in .cache/oracle/T663; takes the capture lock
"""
import argparse
import fcntl
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import endings  # noqa: E402  (T658's harness, the scan codes and the output folder)

h = endings.h
OUT = endings.OUT
# the squad screen's order: eleven, three substitutes, then the rest. Down 0 is the goalkeeper (T Flowers), Down 14 the first of the rest (N Marker).
PLAYERS = {'keeper': (0, 'Flowers'), 'reserve': (14, 'Marker')}


def list_keys(player):
    return ['space'] + ['Down'] * PLAYERS[player][0] + ['s', 'y', 'Return', 'Escape']


def run(o, player, answer, max_weeks):
    name = PLAYERS[player][1]
    tag = f'sale-{player}-{answer}'
    out = {'player': player, 'answer': answer, 'list_keys': list_keys(player), 'steps': [], 'weeks': [], 'offers': []}
    start = o.image()
    for key in out['list_keys']:
        step = h.press(o, key)
        step['private_text'] = o.w.g.screen().text()
        out['steps'].append(step)
    listed = o.image()
    (OUT / f'{tag}-listed.1-0').write_bytes(listed)
    out['listing_changes'] = h.diff(start, listed)
    g = o.w.g
    press = g.press
    state = {'week': 0, 'taken': None}

    def declared(*keys):
        sc = g.screen()
        text = sc.text()
        if state.get('after') is not None:        # the first key after the answered box: what the answer wrote
            state['after']['changes'] = h.diff(state['after'].pop('before'), o.image())
            state['after'] = None
        if player == 'keeper' and state['taken'] is not None and state['week'] > state['taken'] and 'PLAY GAME' in text:      # the week with no goalkeeper
            out.setdefault('prematch', []).append({'digest': sc.digest(), 'key': list(keys), 'last_row': text.splitlines()[-1].strip()})
            if len(out['prematch']) == 12:
                raise RuntimeError('the pre-match screen repeats')
        if keys == ('n',) and name in text and '(Y/N)' in text.splitlines()[-1] and state['taken'] is None:
            state['taken'] = state['week']
            offer = {'week': state['week'], 'draws': o.w.draws, 'screen_sha256': sc.digest(), 'private_text': text, 'key': answer, 'before': o.image()}
            out['offers'].append(offer)
            state['after'] = offer
            keys = (answer,)
        elif '(Y/N)' in text or '(y/n)' in text.lower():
            out.setdefault('other_questions', []).append({'week': state['week'], 'last_row': text.splitlines()[-1].strip(), 'key': list(keys), 'private_text': text})
        return press(*keys)

    g.press = declared
    for week in range(1, max_weeks + 1):
        state['week'] = week
        try:
            img, info = o.week()
        except Exception as error:
            out['week_error'] = {'week': week, 'error': f'{type(error).__name__}: {error}', 'private_screen': g.screen().text(), 'last_events': o.w.events[-30:]}
            break
        (OUT / f'{tag}-week{week:02d}.1-0').write_bytes(img)
        out['weeks'].append({'week': week, 'draws': info['draws'], 'image_sha256': info['image_sha256']})
        print(player, answer, 'week', week, info['draws'], 'offer' if state['taken'] == week else '', flush=True)
        (OUT / f'{tag}.json').write_text(json.dumps(out))
        if state['taken'] is not None and week > state['taken']:
            break
    (OUT / f'{tag}.json').write_text(json.dumps(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--max-weeks', type=int, default=25)
    ap.add_argument('--answers', default='yn')
    ap.add_argument('--player', choices=PLAYERS, default='reserve')
    a = ap.parse_args()
    lock = open(h.ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    OUT.mkdir(parents=True, exist_ok=True)
    o = h.build(h.SAVE)
    if h.sha(o.image()) != h.sha((h.OUT / 'start.1-0').read_bytes()):
        sys.exit('not the start image of the stadium run')
    children = {}
    for answer in a.answers:
        pid = os.fork()
        if not pid:
            run(o, a.player, answer, a.max_weeks)
            sys.stdout.flush()
            os._exit(0)
        children[pid] = answer
    failed = []
    while children:
        pid, status = os.wait()
        name = children.pop(pid)
        if status:
            failed.append(name)
    print('failed', failed)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
