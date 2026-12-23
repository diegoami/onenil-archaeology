#!/usr/bin/env python3
"""A snapshot inside a watched match, so that a restart of the container costs minutes. Private files only (they hold game bytes: rule 14).

    python3 runs/T478/snapshot.py --test [--draws 4000 --at 2000 --image <week image> --again N]    an unbroken stretch of week 1 (or from the image), the same stretch stopped at a snapshot, and a new process going on from it: the draws with their
                                                                     call chains, the shot rows, the 215D counts, the memory and the registers must be equal (takes no lock: the caller holds it)

Taken between two Unicorn slices of a `g.run` that `Week.play` called: the whole guest memory, the CPU context, every attribute of the Guest and the Week (draw count, events, files, queued keys, timer), and the
driver's own dict (shot rows, counters). `restore` puts them into a freshly built oracle with the same hooks; the driver then calls `play_on`, which is `Oracle.week`'s loop without its reset of the Week.
"""
import argparse
import gzip
import hashlib
import os
import pickle
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data'), str(HERE)]
RAM = 0x110000
CODE = ('runtime/emul/match.py', 'runtime/emul/guest.py', 'runtime/emul/oracle.py', 'runtime/emul/team_selection.py', 'runs/T478/shots.py', 'runs/T478/snapshot.py')


def signature():
    import unicorn
    return {'unicorn': unicorn.__version__, **{name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in CODE}}


class Snapshots:
    """Wraps the guest's Unicorn object: before a slice of a `Week.play` run, write a snapshot when `due()` says so. `driver()` returns the driver's picklable dict."""

    def __init__(self, o, path, driver, every=900, due=None, after=None):
        self.o, self.path, self.driver, self.every, self.due, self.after = o, Path(path), driver, every, due, after
        self.signature = signature()      # the code as loaded
        self.next = time.monotonic() + every
        self.uc = o.g.mu
        o.g.mu = self

    def __getattr__(self, name):
        return getattr(self.uc, name)

    def emu_start(self, *args, **kwargs):
        if (self.due() if self.due else time.monotonic() >= self.next) and sys._getframe(2).f_code.co_name == 'play':
            self.write()
            self.next = time.monotonic() + self.every
            if self.after:
                self.after()
        return self.uc.emu_start(*args, **kwargs)

    def write(self):
        g, w = self.o.g, self.o.w
        state = {'signature': self.signature, 'ram': bytes(self.uc.mem_read(0, RAM)), 'context': self.uc.context_save(),
                 'guest': {k: v for k, v in g.__dict__.items() if k != 'mu'}, 'week': {k: v for k, v in w.__dict__.items() if k != 'g'},
                 'draws_before': self.o.draws_before, 'driver': self.driver()}
        temp = self.path.with_suffix('.tmp')
        with gzip.open(temp, 'wb', compresslevel=1) as f:
            pickle.dump(state, f, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(temp, self.path)


def restore(o, path):
    """Put the snapshot into `o` (built as the unbroken run built it, hooks installed); return the driver's dict. Refused when the code or Unicorn differ."""
    with gzip.open(path, 'rb') as f:
        state = pickle.load(f)
    if state['signature'] != signature():
        sys.exit(f'{path}: the snapshot was taken under other code; not resumed')
    g, w = o.g, o.w
    g.mu.mem_write(0, state['ram'])
    g.mu.context_restore(state['context'])
    g.__dict__.update(state['guest'])
    w.__dict__.update(state['week'])
    o.draws_before = state['draws_before']
    return state['driver']


def play_on(o, selections, start, on_boundary=None):
    """`Oracle.week` after its reset of the Week: play to the main menu, repairing the team as declared; return (image, info)."""
    import match
    import oracle
    w = o.w

    def stop_on_input(week):
        for line in week.g.screen().text().splitlines():
            if any(m in line for m in oracle.NEEDS_INPUT):
                raise oracle.NeedsInput(line.strip())
    while True:
        try:
            w.play(max_screens=oracle.MAX_KEY_WAITS, on_boundary=stop_on_input)
            break
        except oracle.NeedsInput as error:
            if o.team_policy is None:
                raise
            import team_selection
            selections.append(team_selection.repair(o, str(error)))
    img = o.image()
    screens = [e for e in w.events[start:] if e['kind'] == 'screen']
    info = {'week': img[oracle.WEEK], 'draws': w.draws - o.draws_before, 'key_waits': len(screens), 'actions': [e.get('action') for e in screens],
            'result': match.result(w.board) if w.board else None, 'unsupported': len(o.g.unsupported), 'image_sha256': oracle.sha(img), 'team_selections': selections}
    o.draws_before = w.draws
    return img, info


def reset(o):
    """What `Oracle.week` does before its loop; return the index of the week's first event."""
    w = o.w
    w.started = w.finished = False
    w.board = None
    w.screen_i = w.run_on = 0
    return len(w.events)


def run_week(o, path, ranges, state, extra=None, every=900, source=None, due=None, after=None, into=None):
    """One week of `o` with snapshots at `path`, going on from one that is there. `ranges` and `state` are what shots.install was given; `extra` is the driver's own lists, filled by its hooks.
    `source` names what the week starts from: a snapshot of another is refused. Return (image, info, meta): meta has `start` (first event), `first_row`, `draws_at_start`, `seconds` and `resumed_at` (the week's draw counts it went on from)."""
    extra = extra or {}
    selections = []
    path = Path(path)
    if path.exists():
        kept = restore(o, path)
        if kept['source'] != source:
            sys.exit(f'{path}: a snapshot of another start; move it away')
        ranges.clear()
        ranges.update(kept['ranges'])
        for name, value in kept['state'].items():
            state.setdefault(name, [])[:] = value
        for name, value in kept['extra'].items():
            extra[name][:] = value
        selections[:] = kept['selections']
        meta = kept['meta']
        meta['resumed_at'].append(o.w.draws - meta['draws_at_start'])
    else:
        meta = {'start': reset(o), 'first_row': len(state.get('rows', [])), 'draws_at_start': o.w.draws, 'resumed_at': [], 'seconds': 0}
    if into is not None:
        into.update(meta)
        meta = into
    began, before = time.monotonic(), meta['seconds']

    def driver():
        meta['seconds'] = round(before + time.monotonic() - began)
        return {'ranges': ranges, 'state': state, 'extra': extra, 'selections': selections, 'meta': meta, 'source': source}
    taken = Snapshots(o, path, driver, every=every, due=due, after=after)
    try:
        img, info = play_on(o, selections, meta['start'])
    finally:
        o.g.mu = taken.uc
    meta['seconds'] = round(before + time.monotonic() - began)
    path.unlink(missing_ok=True)
    return img, info, meta


# -- the check ---------------------------------------------------------------------------------------

class Enough(Exception):
    pass


def stretch(mode, limit, at, folder, image=None, again=None):
    """One leg: 'whole' (no snapshot), 'break' (a snapshot at `at` draws, then the process dies), 'again' (go on from it, take another at `again` draws and die), 'resume' (go on from the last one)."""
    import oracle
    import configuration as cfg
    import shots
    import scorers
    sys.path.insert(0, str(ROOT / 'runs/T494'))
    import goallist
    raw = (Path(image) if image else ROOT / '.cache/One-Nil96/SAVE1.1-0').read_bytes()
    o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
    cfg.set_watch(o, 1)
    ranges, state, goal_lists, last_tick = {}, {}, [], []
    shots.install(o.w, ranges, state)
    goallist.hooks(o.w, scorers.block(raw, 'DS:DCBA')[0], goal_lists, last_tick)

    def stop(g):
        if o.w.draws - o.draws_before >= limit:
            raise Enough
    o.w.g.code_hook('24BC:0CFD', stop)
    # the same `run_week` the drivers call
    path, meta = folder / ('whole.pkl.gz' if mode == 'whole' else 'test.pkl.gz'), {}
    target = {'break': at, 'again': again}.get(mode)
    try:
        run_week(o, path, ranges, state, extra={'goal_lists': goal_lists, 'last_tick': last_tick}, every=10**9, source='test',
                 due=lambda: target is not None and o.w.draws - o.draws_before >= target, after=lambda: os._exit(7), into=meta)
    except Enough:
        pass
    events = o.w.events[meta['start']:]
    digest = lambda v: hashlib.sha256(repr(v).encode()).hexdigest()
    out = {'draws': o.w.draws - o.draws_before, 'events': digest([(e['kind'], e.get('n'), e.get('callers'), e.get('value'), e.get('draws'), e.get('digest'), e.get('action')) for e in events]),
           'rows': digest(state['rows']), 'row_count': len(state['rows']), 'goals': sum(r['kind'] == 'goal' for r in state['rows']), 'ranges': digest(sorted(ranges.items())),
           'goal_lists': digest(goal_lists), 'last_tick': digest(last_tick), 'repairs': sum(1 for r in o.g.keys_delivered if r[0] == 'Escape'),
           'ram': hashlib.sha256(o.g.mem(0, RAM)).hexdigest(), 'registers': {r: o.g.reg(r) for r in ('ax', 'bx', 'cx', 'dx', 'si', 'di', 'bp', 'sp', 'ip', 'cs', 'ds', 'es', 'ss', 'eflags')}, 'budget': o.g.budget}
    with open(folder / f'{mode}.pkl', 'wb') as f:
        pickle.dump(out, f)
    print(mode, 'resumed at', meta['resumed_at'], 'goals', out['goals'], 'repair Escapes', out['repairs'], 'goal lists', [(x['at'], [s['count'] for s in x['sides']]) for x in goal_lists + last_tick])


def test(limit, at, image=None, again=None):
    folder = ROOT / '.cache/oracle/T478/snapshot-test'
    folder.mkdir(parents=True, exist_ok=True)
    took = {}
    for name in ('test.pkl.gz', 'whole.pkl.gz', 'test.tmp'):
        (folder / name).unlink(missing_ok=True)
    legs = ('whole', 'break') + (('again',) if again else ()) + ('resume',)
    for mode in legs:
        t = time.time()
        command = [sys.executable, '-B', str(Path(__file__)), '--stretch', mode, '--draws', str(limit), '--at', str(at)]
        command += (['--image', str(image)] if image else []) + (['--again', str(again)] if again else [])
        status = subprocess.run(command).returncode
        took[mode] = round(time.time() - t)
        print(mode, 'status', status, took[mode], 's', flush=True)
        if status != (7 if mode in ('break', 'again') else 0):
            return 1
    whole, resumed = (pickle.load(open(folder / f'{m}.pkl', 'rb')) for m in ('whole', 'resume'))
    differs = [k for k in whole if whole[k] != resumed[k]]
    print(f"draws {whole['draws']}, {whole['row_count']} shot rows, {whole['goals']} goals, snapshot at {at}{f' and {again}' if again else ''}, {(folder / 'test.pkl.gz').stat().st_size:,} bytes: {'identical' if not differs else 'DIFFERENT in ' + str(differs)}")
    return 1 if differs else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--test', action='store_true')
    ap.add_argument('--stretch', choices=('whole', 'break', 'again', 'resume'))
    ap.add_argument('--image', help='start from this week image instead of the shipped save')
    ap.add_argument('--again', type=int, help='a second snapshot, taken by a resumed process, at this draw')
    ap.add_argument('--draws', type=int, default=4000)
    ap.add_argument('--at', type=int, default=2000)
    a = ap.parse_args()
    if a.stretch:
        stretch(a.stretch, a.draws, a.at, ROOT / '.cache/oracle/T478/snapshot-test', a.image, a.again)
        return 0
    if a.test:
        return test(a.draws, a.at, a.image, a.again)
    ap.print_help()
    return 2


if __name__ == '__main__':
    sys.exit(main())
