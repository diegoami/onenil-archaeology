#!/usr/bin/env python3
"""T709 (F701): week 1 of a new game onenil made (`oracle/T709/newgame-mNN.1-0`), watched, nothing forced, with every entry of 1AE2 that takes the path through 1B34.

    python3 runs/T709/week_chain.py mNN <sha256>    week.py with, at each hit, the whole chain of callers up the BP chain (`chain`); the caller holds .cache/capture.lock

Code hooks only. For each hit: the return address, the word in [bp-4] before the 20h, the returns of up to three callers above, and the candidates for what left the
word: the draw of 1BD6 (1BF1), the last push of DI at 1F3B with its slot, the previous 1AE2 call's [bp-6] and [bp-2] with theirs, and the harness's segments.
The record is runs/T709/newgame-mNN-r0001.json (addresses, numbers and digests only).
"""
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data'), str(ROOT / 'runs/T478')]
OUT = ROOT / '.cache/oracle/T709'
IMAGES = {'m01': '09e25c46c432345e3d3a11d910fdb8f9c2c49999019a822de6b2aa23dba66f1f', 'm02': '4ffbbadb0a05de1ad0d6c8c461734f2248393cc0503911e4fa047195b8546bfc'}


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


def chain(g, depth=24):
    import listing
    ss, bp, cs, ip = g.reg('ss'), g.reg('bp'), g.reg('cs'), g.reg('ip')
    out = []
    for _ in range(depth):
        form = listing.frame_form((cs - g.load) & 0xFFFF, ip)
        if form is None or not bp:
            out.append('?')
            break
        ip, cs, bp = g.word_at(ss * 16 + bp + 2), g.word_at(ss * 16 + bp + 4) if form == 'far' else cs, g.word_at(ss * 16 + bp)
        out.append(g.image_address(cs, ip))
    return out


def main():
    name = sys.argv[1]
    IMAGES[name] = sys.argv[2]
    import oracle
    import scorers
    import snapshot
    raw = (OUT / f'img/newgame-{name}.1-0').read_bytes()
    assert sha(raw) == IMAGES[name], 'not the image'
    assert scorers.block(raw, '[DS:D7D2]')[0xF2] == 1, 'Watch match is not on in the image'
    o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
    g, w = o.g, o.w
    hits, keep, meta = [], [{'calls': 0, 'r': None, 'push': None, 'previous': None}], {}

    def word(off):
        return int.from_bytes(g.mem(g.reg('ss') * 16 + (off & 0xFFFF), 2), 'little')

    def entry(g_):
        keep[0]['calls'] += 1

    def drawn(g_):
        keep[0]['r'] = g.reg('ax')

    def pushed(g_):
        keep[0]['push'] = [(g.reg('sp') - 2) & 0xFFFF, g.reg('di')]

    def adds(g_):
        bp, frames = g.reg('bp'), []
        up = bp
        for _ in range(4):
            frames.append(f'{word(up + 2):04X}')
            up = word(up)
        k = keep[0]
        hits.append({'chain': chain(g_), 'draw': w.draws - meta['draws_at_start'], 'from': frames[0], 'above': frames[1:], 'slot': (bp - 4) & 0xFFFF, 'value': word(bp - 4), 'r_of_1BD6': k['r'],
                     'last_1F33_push': k['push'], 'previous_call': k['previous'], 'cs': g.reg('cs'), 'ss': g.reg('ss'), 'sp_bp': bp,
                     'segments': {f'{a:04X}': g.rd(a + 2) for a in (0xD7BA, 0xD7BE, 0xD7C2, 0xD7CA, 0xD7CE, 0xD7D2)}})

    def done(g_):
        keep[0]['previous'] = {'from': f"{word(g.reg('bp') + 2):04X}", 's': word(g.reg('bp') - 6), 'result': word(g.reg('bp') - 2),
                               'slot_s': (g.reg('bp') - 6) & 0xFFFF, 'slot_result': (g.reg('bp') - 2) & 0xFFFF}

    for address, fn in (('0AB9:1AE2', entry), ('0AB9:1BF1', drawn), ('0AB9:1F3B', pushed), ('0AB9:1B34', adds), ('0AB9:1BCF', done)):
        g.code_hook(address, fn)
    began = time.time()
    img, info, _ = snapshot.run_week(o, OUT / f'week-{name}.pkl.gz', {}, {}, extra={'hits': hits, 'keep': keep}, source=sha(raw), into=meta)
    events = w.events[meta['start']:]
    sequence = [[list(e['callers'][:6]), e['n'], e['value']] for e in events if e['kind'] == 'draw']
    club = scorers.block(raw, 'DS:DCBA')[0]
    week = raw[oracle.WEEK]
    byte = scorers.block(img, '[DS:D7CE]')[58 * (club - 1) + week]
    record = {'schema': 'onenil-arch/t709-newgame/1', 'image': name, 'start_image_sha256': sha(raw), 'club': club, 'week_before': week, 'week_after': img[oracle.WEEK],
              'draws': len(sequence), 'sequence_sha256': sha(json.dumps(sequence, separators=(',', ':')).encode()), 'image_sha256': sha(img), 'result_byte': byte,
              'goals_for': byte & 0xF, 'goals_against': byte >> 4, 'team_selections': len(info['team_selections']), 'resumed_at': meta['resumed_at'],
              'calls_of_1AE2': keep[0]['calls'], 'seconds': round(time.time() - began), 'hits': hits,
              'harness': {p: sha((ROOT / p).read_bytes()) for p in ('runtime/emul/match.py', 'runtime/emul/guest.py', 'runtime/emul/oracle.py', 'runs/T478/snapshot.py', 'runs/T709/week_chain.py')}}
    (OUT / f'newgame-{name}.1-0').write_bytes(img)
    n = 1
    while (HERE / f'newgame-{name}-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'newgame-{name}-r{n:04d}.json', 'x') as f:
        f.write(json.dumps(record, separators=(',', ':')) + '\n')
    print('landed', name, len(sequence), record['image_sha256'][:8], len(hits), flush=True)


if __name__ == '__main__':
    main()
