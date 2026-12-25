#!/usr/bin/env python3
"""T711 (F703): a new contract on the terms the game proposes, from the image after a week of T704's season, loaded in a new session.

    python3 runs/T711/run.py a|b|c <week>     one case a process (memory); the caller holds nothing: the capture lock is taken here

a: the squad page, `n` on the man at place 1, five `Return`, `space`, `Escape`, `Escape`. b: the same with place 17 (`Down` 16 first). c: a, then one week.
Writes `<case>-r0001.json` (the next free number), never over one; values only there and in VALUES.md."""
import fcntl
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
NAMES = ('[DS:DCCC]', '[DS:DCD4]', '[DS:D7AA]')
PLACE = {'a': 1, 'b': 17, 'c': 1}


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
            row = {'block': name, 'at': k, 'length': j - k}
            if name in NAMES:
                row['after_sha256'] = sha(b[k:j])
            else:
                row.update(before=a[k:j].hex(), after=b[k:j].hex())
            out.append(row)
            k = j
        start += size
    return out


class Refused(Exception):
    pass


def main():
    case, week = sys.argv[1], int(sys.argv[2])
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    import oracle
    import team_selection as ts
    path = f'.cache/oracle/T704/run2/week-{week:02d}.1-0'
    raw = (ROOT / path).read_bytes()
    o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
    g = o.w.g
    g.code_hook('24BC:19A6', lambda g: g.put(g.reg('ss') * 16 + ((g.reg('sp') + 4) & 0xFFFF), b'\0\0'))
    assert o.image() == raw and g.rd(0x037E, 1) == 1
    club = g.rd(0xDCBA + g.mem(g.far(0xD7D2) + 4, 1)[0] - 1, 1)
    place = PLACE[case]
    player = ts.roster(g, club)[place - 1]
    keys, start_draws = [], o.w.draws
    main_row = g.rd(0x00E0, 1)

    def key(name):
        before = o.w.draws
        g.press(name)
        assert g.run(max_steps=400_000_000), name
        keys.append({'key': name, 'draws': o.w.draws - before, 'screen': g.screen().digest()[:12]})
        return g.screen().text()

    key('space')
    for _ in range(place - 1):
        key('Down')
    text = key('n')
    assert 'PLAYER CONTRACT' in text and ts.selected(g) == place
    for _ in range(5):
        text = key('Return')
    answer = next(line.strip() for line in text.splitlines() if 'hit any key' in line)
    for name in ('space', 'Escape', 'Escape'):
        key(name)
    assert 'PLAY NEXT GAME' in g.screen().text()
    after = o.image()
    record = {'schema': 'onenil-arch/t711/1', 'case': case, 'start': path, 'start_sha256': sha(raw), 'club': club, 'place': place, 'player': player,
              'main_row_at_entry': main_row, 'keys': keys, 'menu_draws': o.w.draws - start_draws, 'answer': answer, 'image_sha256': sha(after),
              'changes': changes(raw, after)}
    if case == 'c':
        o.draws_before = o.w.draws
        mark = len(o.w.events)
        play = o.w.play

        def checked(max_screens, on_boundary=None, **kw):
            def boundary(w):
                on_boundary(w)
                line = next((t.strip() for t in g.screen().text().splitlines() if 'has too many ' in t or 'has no goalkeeper' in t), None)
                if line:
                    raise Refused(line)
            return play(max_screens=max_screens, on_boundary=boundary, **kw)
        o.w.play = checked
        try:
            image, info = o.week()
        except Refused as error:
            image, info, refused = None, None, str(error)
        events = [e for e in o.w.events[mark:] if e['kind'] == 'draw']
        sequence = [[list(e['callers'][:6]), e['n'], e['value']] for e in events]
        if image is None:
            record['week'] = {'week_before': raw[oracle.WEEK], 'refused': refused.split(' has ', 1)[1], 'draws_before_the_refusal': len(events)}
        else:
            record['week'] = {'week_before': raw[oracle.WEEK], 'week_after': image[oracle.WEEK], 'draws': len(events),
                          'sequence_sha256': sha(json.dumps(sequence, separators=(',', ':')).encode()), 'image_sha256': sha(image),
                          'result': info['result'], 'team_selections': len(info['team_selections'])}
            (ROOT / '.cache/oracle/T711').mkdir(exist_ok=True)
            (ROOT / f'.cache/oracle/T711/c-week-{week:02d}.1-0').write_bytes(image)
    n = 1
    while (HERE / f'{case}-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'{case}-r{n:04d}.json', 'x') as handle:
        handle.write(json.dumps(record, separators=(',', ':')) + '\n')
    print(case, week, 'done')


if __name__ == '__main__':
    main()
