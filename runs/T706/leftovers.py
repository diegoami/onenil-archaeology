#!/usr/bin/env python3
"""T706 (F699): what a visit to the seasonal-history viewer leaves outside the saved blocks, and whether the next week reads it.

    python3 runs/T706/leftovers.py            after season.py (the caller holds .cache/capture.lock); writes runs/T706/leftovers-rNNNN.json
    python3 runs/T706/leftovers.py STAGE      one stage alone: diff, control, visit (one emulated machine a process: they are large)

Two machines from the same image and season file, Watch off: one visits the viewer (the season, League tables, Squads, CONTINUE), one does not; both
have the main menu's bar on Seasonal history. All memory up to A0000h outside the saved blocks is compared. Then the next week is played from each, and from the
control with every differing byte filled with 00h, FFh and A5h. (Memory hooks for "read before written" make Unicorn's memory grow by gigabytes: not used.)
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data'), str(ROOT / 'runs/T658')]
import harness  # noqa: E402

OUT = ROOT / '.cache/oracle/T706'
TOP = 0xA0000
VISIT = ['Return', 'Return', 'Return', 'Escape', 'Down', 'Down', 'Down', 'Down', 'Down', 'Return', 'Escape', 'Down', 'Return', 'Escape']


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


def machine(visit):
    """The image loaded, the bar on Seasonal history, the viewer visited or not."""
    o = harness.build(OUT / 'after.1-0', watch=0)
    g = o.w.g
    g.files['SAVE1.95'] = (OUT / 'file-SAVE1.95').read_bytes()
    g.files['SAVE1.1-0'] = (OUT / 'after.1-0').read_bytes()
    harness.to_row(o, 15)
    steps = []
    if visit:
        for key in VISIT:
            f = harness.press(o, key)
            steps.append(dict(f, row=g.rd(0x28, 1), viewer=g.rd(0x8606, 1), main_menu='PLAY NEXT GAME' in g.screen().text()))
    return o, steps


def diff():
    """Both machines' memory, one after the other, outside the saved blocks."""
    import save
    out = {}
    for name, visit in (('control', False), ('visit', True)):
        o, steps = machine(visit)
        ds = o.w.g.DS * 16
        saved = set()
        for dest, size in save.BLOCKS:
            at = o._addr(dest)
            saved.update(range(at, at + size))
        out[name] = {'ram': bytes(o.w.g.mu.mem_read(0, TOP)), 'saved': saved, 'ds': ds, 'image': sha(o.image()), 'steps': steps,
                     'files': {k: sha(v) for k, v in o.w.g.files.items() if k.startswith('SAVE1')}}
        heap = {'ss': o.w.g.reg('ss'), 'sp': o.w.g.reg('sp')}
        out[name]['stack'] = heap
        del o
    c, v = out['control'], out['visit']
    assert c['saved'] == v['saved'] and c['ds'] == v['ds']
    differ = [i for i in range(TOP) if c['ram'][i] != v['ram'][i] and i not in c['saved']]
    runs = []
    for i in differ:
        if runs and i == runs[-1][1]:
            runs[-1][1] = i + 1
        else:
            runs.append([i, i + 1])
    doc = {'ds': c['ds'], 'runs': runs, 'saved_bytes_that_differ': sum(1 for i in c['saved'] if i < TOP and c['ram'][i] != v['ram'][i]),
           'differing_bytes_outside': len(differ), 'images_before_week': [c['image'], v['image']], 'visit': v['steps'], 'stack_at_the_menu': v['stack'], 'files_after': v['files']}
    (OUT / 'diff.json').write_text(json.dumps(doc) + '\n')


def week(name):
    """One week, Watch off. control and visit: as the two machines are. fill-XX: the control with every differing byte set to XXh first."""
    doc = json.loads((OUT / 'diff.json').read_text())
    o, _ = machine(name == 'visit')
    g = o.w.g
    if name.startswith('fill-'):
        for s, e in doc['runs']:
            g.put(s, bytes([int(name[5:], 16)]) * (e - s))
    start, o.draws_before = len(o.w.events), o.w.draws
    _, info = o.week()
    draws = [[list(e['callers'][:6]), e['n'], e['value']] for e in o.w.events[start:] if e['kind'] == 'draw']
    (OUT / f'week-{name}.json').write_text(json.dumps({'draws': info['draws'], 'sequence_sha256': sha(json.dumps(draws, separators=(',', ':')).encode()),
                                                        'image_sha256': info['image_sha256']}) + '\n')


STAGES = ('control', 'visit', 'fill-00', 'fill-FF', 'fill-A5')


def main():
    if len(sys.argv) > 1:
        diff() if sys.argv[1] == 'diff' else week(sys.argv[1])
        return
    for stage in ('diff',) + STAGES:
        status = subprocess.run([sys.executable, '-B', __file__, stage]).returncode
        print('done', stage, status, flush=True)
    doc = json.loads((OUT / 'diff.json').read_text())
    weeks = {n: json.loads((OUT / f'week-{n}.json').read_text()) if (OUT / f'week-{n}.json').exists() else None for n in STAGES}
    ds = doc['ds']
    where = lambda i: f'DS:{i - ds:04X}' if ds <= i < ds + 0x10000 else f'linear {i:05X}'
    record = {'schema': 'onenil-arch/t706-viewer-leftovers/1', 'image_sha256': sha((OUT / 'after.1-0').read_bytes()), 'season_file_sha256': sha((OUT / 'file-SAVE1.95').read_bytes()),
              'ds_linear': ds, **{k: doc[k] for k in ('visit', 'stack_at_the_menu', 'files_after', 'images_before_week', 'saved_bytes_that_differ', 'differing_bytes_outside')},
              'runs': [[where(s), e - s] for s, e in doc['runs']], 'weeks': weeks,
              'harness': {p: sha((ROOT / p).read_bytes()) for p in ('runtime/emul/match.py', 'runtime/emul/guest.py', 'runtime/emul/oracle.py', 'runs/T658/harness.py', 'runs/T706/leftovers.py')}}
    n = 1
    while (HERE / f'leftovers-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'leftovers-r{n:04d}.json', 'x') as f:
        f.write(json.dumps(record, separators=(',', ':')) + '\n')
    print(json.dumps({k: v for k, v in record.items() if k not in ('harness', 'visit', 'files_after')}, indent=1)[:3500])


if __name__ == '__main__':
    main()
