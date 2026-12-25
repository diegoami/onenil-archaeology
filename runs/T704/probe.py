#!/usr/bin/env python3
"""T704: week 3 again from the kept image after week 2, loaded anew: action 4's image, and the week with and without action 5.

    python3 runs/T704/probe.py       private images under .cache/oracle/T704/probe/; writes probe-rNNNN.json (the session holds the capture lock)"""
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
OUT = ROOT / '.cache/oracle/T704'
SCRIPT = json.loads((HERE / 'script.json').read_text())
KEYS = {action['id']: action['keys'] for action in SCRIPT['actions']}
EXTRA = {'s': 0x1F, 'Home': 0x47}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def play(team, out):
    import guest
    import oracle
    for name, code in EXTRA.items():
        guest.SCAN.setdefault(name, code)
    o = oracle.Oracle((OUT / 'run/week-02.1-0').read_bytes(), team_policy=SCRIPT['start']['team_policy'])
    g = o.w.g
    g.code_hook('24BC:19A6', lambda g: g.put(g.reg('ss') * 16 + ((g.reg('sp') + 4) & 0xFFFF), b'\0\0'))
    loaded = o.image()
    for key in KEYS[4]:
        g.press(key)
        assert g.run(max_steps=400_000_000)
    after4 = o.image()
    state = {'left': list(team)}
    press = g.press

    def declared(*keys):
        if state['left'] and 'PLAY GAME' in g.screen().text():
            while state['left']:
                press(state['left'].pop(0))
                if state['left']:
                    assert g.run(max_steps=400_000_000)
            return
        return press(*keys)

    g.press = declared
    o.draws_before = o.w.draws
    image, info = o.week()
    for name, data in (('after-action-4.1-0', after4), (out + '.1-0', image)):
        (OUT / 'probe' / name).write_bytes(data)
    (OUT / 'probe' / (out + '.json')).write_text(json.dumps({'loaded': sha(loaded), 'after_action_4': sha(after4),
                                                           'week': sha(image), 'draws': info['draws'], 'keys_left': len(state['left'])}))


def differences(a, b):
    import save
    at, out = 0, []
    for destination, size in save.BLOCKS:
        out += [[destination, i, a[at + i], b[at + i]] for i in range(size) if a[at + i] != b[at + i]]
        at += size
    return out


def main():
    (OUT / 'probe').mkdir(parents=True, exist_ok=True)
    children = []
    for name, team in (('with-5', KEYS[5]), ('without-5', [])):
        pid = os.fork()
        if not pid:
            play(team, name)
            os._exit(0)
        children.append(pid)
        os.waitpid(pid, 0)
    read = lambda name: (OUT / 'probe' / name).read_bytes()
    doc = {'schema': 'onenil-arch/t704-probe/1', **{name: json.loads((OUT / 'probe' / (name + '.json')).read_text())
                                                   for name in ('with-5', 'without-5')},
           'after_action_4_against_week_2': differences(read('../run/week-02.1-0'), read('after-action-4.1-0')),
           'with_5_against_without_5': differences(read('without-5.1-0'), read('with-5.1-0'))}
    n = 1
    while (HERE / f'probe-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'probe-r{n:04d}.json', 'x') as f:
        f.write(json.dumps(doc, separators=(',', ':')) + '\n')
    print(json.dumps(doc)[:3000])


if __name__ == '__main__':
    main()
