#!/usr/bin/env python3
"""T704 (F697): what single actions of the recorded season did. Loads the private image before the action's week, sets the squad list's bar (DS:037E, kept by the
program outside the save), sends the script's keys and accepts the replay only when the image after them is the one the week's record holds (a main-menu action)
or the week ends at the recorded image (a team-screen action). Name tables are reported as place, length and digest, never values.

    python3 runs/T704/replay.py [more]   holds `.cache/capture.lock`; writes `replay-r0001.json` (`more`: r0002), never over one
"""
import fcntl
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
NAMES = ('[DS:DCCC]', '[DS:DCD4]', '[DS:D7AA]')
SCRIPT = {a['id']: a for a in json.loads((HERE / 'script.json').read_text())['actions']}
CASES = [(6, 9), (11, 14), (16, 18), (24, 23)]
MORE = [(4, 7), (9, 12), (27, 24)]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def changes(before, after):
    import save
    out, start = [], 0
    for name, size in save.BLOCKS:
        a, b = before[start:start + size], after[start:start + size]
        k = 0
        while k < size:
            if a[k] == b[k]:
                k += 1
                continue
            j = k
            while j < size and a[j] != b[j]:
                j += 1
            run = {'block': name, 'at': k, 'length': j - k}
            if name in NAMES:
                run['after_sha256'] = sha(b[k:j])
            else:
                run.update(before=a[k:j].hex(), after=b[k:j].hex())
            out.append(run)
            k = j
        start += size
    return out


def main():
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    import guest
    import oracle
    import configuration as cfg
    for name, code in {'s': 0x1F, 'h': 0x23, 'f': 0x21, 'u': 0x16, 't': 0x14, 'Home': 0x47, 'End': 0x4F}.items():
        guest.SCAN.setdefault(name, code)
    rows = []
    cases, out = (MORE, 'replay-r0002.json') if 'more' in sys.argv[1:] else (CASES, 'replay-r0001.json')
    for week, number in cases:
        action = SCRIPT[number]
        record = json.loads((HERE / f'weeks2/week-{week:02d}.json').read_text())
        done = next(a for a in record['actions'] if a['id'] == number)
        raw = (ROOT / f'.cache/oracle/T704/run2/week-{week - 1:02d}.1-0').read_bytes()
        assert sha(raw) == record['start_image_sha256']
        bars = [1] if number == 23 else range(1, 21)
        found = None
        for bar in bars:
            o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
            g = o.w.g
            g.code_hook('24BC:19A6', lambda g: g.put(g.reg('ss') * 16 + ((g.reg('sp') + 4) & 0xFFFF), b'\0\0'))
            g.put(g.DS * 16 + 0x037E, bytes([bar]))
            if action['screen'] == 'main':
                g.put(g.DS * 16 + 0x00E0, bytes([done['row_at_entry']]))
                before = o.image()

                def one(key):
                    g.press(key)
                    assert g.run(max_steps=400_000_000), key
                keys = [k[0] for k in done['keys']]
                for key in keys:
                    one(key)
                after = o.image()
                if sha(after) == done['image_sha256']:
                    found = {'bar_at_entry': bar, 'proof': 'image after the action equals the record', 'changes': changes(before, after)}
                    break
            else:
                state = {'left': list(action['keys']), 'sent': False, 'before': None, 'after': None}
                press = g.press

                def declared(*keys, state=state, press=press, g=g, o=o):
                    if state['left'] and 'PLAY GAME' in g.screen().text():
                        state['before'] = o.image()
                        while state['left']:
                            press(state['left'].pop(0))
                            if state['left']:
                                assert g.run(max_steps=400_000_000)
                        state['after'] = 'pending'
                        return
                    if state['after'] == 'pending':
                        state['after'] = o.image()
                    return press(*keys)
                g.press = declared
                image, info = o.week()
                if sha(image) == record['image_sha256']:
                    found = {'bar_at_entry': bar, 'proof': 'image after the week equals the record', 'changes': changes(state['before'], state['after'])}
                    break
            print('week', week, 'action', number, 'bar', bar, 'not the recorded image', flush=True)
        rows.append({'week': week, 'action': number, **(found or {'proof': None})})
        print('week', week, 'action', number, found and (found['bar_at_entry'], len(found['changes'])), flush=True)
    with open(HERE / out, 'x') as handle:
        handle.write(json.dumps({'task': 'T704', 'code': 'runs/T704/replay.py', 'actions': rows}, indent=1) + '\n')


if __name__ == '__main__':
    main()
