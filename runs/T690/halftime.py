#!/usr/bin/env python3
"""T690 (F685): what T661's half-time team screen writes. From T661's kept snapshot before half time (runs/T478/snapshot.py), the week is played on as the capture
played it (Space at the message, Return at the team screen); the save image and the match bytes are read at `0AB9:7E4C` (the call of `D5D6(0)`) and at `7E4F` (its return),
where the run stops. Takes .cache/capture.lock. Writes runs/T690/half-time-r0001.json.
"""
import fcntl
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data'), str(ROOT / 'runs/T478')]
NAME_BLOCKS = ('[DS:DCCC]', '[DS:DCD4]', '[DS:D7AA]')          # names: place, length and digest only


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


class Done(Exception):
    pass


def main():
    import oracle
    import configuration as cfg
    import save
    import snapshot
    path = HERE / 'half-time-r0001.json'
    assert not path.exists(), 'records are never overwritten (rule 13)'
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    (image,) = (ROOT / '.cache/oracle/T619/images').glob('week-07-*.1-0')
    raw = image.read_bytes()
    o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
    cfg.set_watch(o, 1)
    g, w = o.g, o.w
    taken = {}

    def read(g_):
        club = g.rd(0xDCBA, 1)
        record = g.far(0xD7C2) + 62 * (club - 1)
        rows = g.far(0xD7BE)
        squad = [g.word_at(record + 2 * k) for k in range(20)]
        eleven = [{'place': p, 'id': i, 'byte_8': g.mem(rows + 15 * i + 8, 1)[0], 'byte_0B': g.mem(rows + 15 * i + 11, 1)[0]} for p, i in enumerate(squad[:11], 1) if i]
        return {'draw': w.draws - meta['draws_at_start'], 'club': club, 'D6E0': [g.rd(0xD6E0, 1), g.rd(0xD6E1, 1)], 'D6DE': [g.rd(0xD6DE, 1), g.rd(0xD6DF, 1)], 'D6E2': g.rd(0xD6E2, 1),
                'squad': squad, 'cannot_play': [e for e in eleven if not 0 < e['byte_8'] < 128 or e['byte_0B'] & 0xA6], 'image': o.image()}

    def at(name):
        def hook(g_):
            if name not in taken:
                taken[name] = read(g_)
                if name == '7E4F':
                    raise Done
        return hook
    g.code_hook('0AB9:7E4C', at('7E4C'))
    g.code_hook('0AB9:7E4F', at('7E4F'))
    keep = ROOT / '.cache/oracle/T661/run/keep-half.pkl.gz'
    kept = snapshot.restore(o, keep)
    assert kept['source'] == sha(raw)
    meta = kept['meta']
    first = len(w.events)
    try:
        snapshot.play_on(o, kept['selections'], meta['start'])
    except Exception as error:
        if '7E4F' not in taken:
            raise error
    before, after = taken['7E4C'].pop('image'), taken['7E4F'].pop('image')
    differences, offset = [], 0
    for block, size in save.BLOCKS:
        a, b = before[offset:offset + size], after[offset:offset + size]
        changed = [i for i in range(size) if a[i] != b[i]]
        if block in NAME_BLOCKS and changed:
            differences.append({'block': block, 'offset': changed[0], 'length': changed[-1] - changed[0] + 1, 'new_sha256': sha(b[changed[0]:changed[-1] + 1])})
        else:
            differences += [{'block': block, 'offset': i, 'old': a[i], 'new': b[i]} for i in changed]
        offset += size
    control = json.loads((ROOT / 'runs/T661/run-r0001.json').read_text())
    record = {'task': 'T690', 'from': 'T661 keep-half', 'snapshot_sha256': sha(keep.read_bytes()), 'start_image_sha256': sha(raw), 'keys': [e.get('action') for e in w.events[first:] if e['kind'] == 'screen'],
              'image_sha256_7E4C': sha(before), 'image_sha256_7E4F': sha(after), '7E4C': taken['7E4C'], '7E4F': taken['7E4F'], 'differences': differences,
              'capture_screens_at_half': [s for s in control['screens'] if s[0] == taken['7E4C']['draw']]}
    path.write_text(json.dumps(record, separators=(',', ':')) + '\n')
    print(json.dumps(record, indent=None))


if __name__ == '__main__':
    main()
