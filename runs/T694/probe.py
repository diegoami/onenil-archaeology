#!/usr/bin/env python3
"""T694 (F689): two cases of a watched match F672 leaves open, from kept snapshots as runs/T677/probe.py does them.

    python3 runs/T694/probe.py NAME [--lock-held] [--draws N]     NAME: keeper-bench keeper-none r-first-extra r-second-extra

keeper-*: T661's week 8 from its snapshot before half time. DECLARED interventions at the first match poll from draw 83,000: the goalkeeper's fitness byte (+8 of the
15-byte row) := 0 and DS:D6E2 := 1, what the injury routine writes; in keeper-bench also the squad words of places 14 and 18 are exchanged, which puts the reserve keeper
on the bench. The process forks at the notice. r-*-extra: T660's week 41 from its snapshot at 7E73 or 7EBE, R at the first poll 400 polls on with the clock running.
"""
import argparse
import fcntl
import gzip
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data'), str(ROOT / 'runs/T478'), str(ROOT / 'runs/T642')]
import keyscript  # noqa: E402

OUT = ROOT / '.cache/oracle/T694'
SOURCES = {'T660': (40, 'runs/T660/order-and-own-tactic-script.json'), 'T661': (7, 'runs/T661/after-goal-sub-view-script.json')}
# name: (capture, kept snapshot)
PROBES = {'keeper-bench': ('T661', 'keep-half'), 'keeper-none': ('T661', 'keep-half'), 'r-first-extra': ('T660', 'keep-7E73'), 'r-second-extra': ('T660', 'keep-7EBE')}
VARIANTS = {'keeper-bench': ('nokey', 'escape', 'change'), 'keeper-none': ('nokey', 'escape', 'change', 'screen-escape')}
STATE = {'D074': (0xD074, 1), 'D075': (0xD075, 1), 'D0B8': (0xD0B8, 1), 'D0B9': (0xD0B9, 1), 'D0BA': (0xD0BA, 1), 'D0AE': (0xD0AE, 2), 'D0B4': (0xD0B4, 2), 'D1CC': (0xD1CC, 1), 'D6E2': (0xD6E2, 1),
         'D6E0': (0xD6E0, 1), 'D6E1': (0xD6E1, 1), 'goals_0': (0xD0C4, 1), 'goals_1': (0xD0C5, 1)}
AFTER_NOTICE = 4000


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


class Enough(Exception):
    pass


class Probe:
    def __init__(self, name, limit):
        import oracle
        import configuration as cfg
        import snapshot
        self.name, self.variant, self.limit, self.single, self.poll_at = name, 'run', limit, False, None
        capture, keep = PROBES[name]
        week, script = SOURCES[capture]
        (image,) = (ROOT / '.cache/oracle/T619/images').glob(f'week-{week:02d}-*.1-0')
        raw = image.read_bytes()
        self.o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
        cfg.set_watch(self.o, 1)
        g, w = self.o.g, self.o.w
        self.ks = keyscript.KeyScript(json.loads((ROOT / script).read_text()))
        self.pids, self.plan, self.marks, self.screens_seen, self.forked, self.ticks_after = [], None, [], [], False, 0
        self.key_draw, self.pressed, self.trace = None, False, []
        self.result_later, self.result_pressed = [], []
        # mine first: what a hook appends is there when the script's own hook runs
        g.code_hook('0AB9:7916', self.on_poll)
        g.code_hook('24BC:19A6', self.on_notice)
        g.code_hook('24BC:0C17', self.on_wait)
        g.code_hook('0AB9:E1BF', self.on_result)
        g.code_hook('0AB9:7A02', self.on_tick)
        for address in ('0AB9:7DD3', '0AB9:7E73', '0AB9:7EBE', '0AB9:8434', '0AB9:DB68', '1998:045C', '0AB9:D5D6', '0AB9:E008', '0AB9:6A7A', '0AB9:6849', '0AB9:6885', '0AB9:7EF0'):
            g.code_hook(address, lambda g_, address=address: self.mark(g_, address))
        self.ks.install(w)
        g.code_hook('24BC:0C17', self.on_wait_after)
        g.code_hook('24BC:0CFD', self.on_draw)
        path = ROOT / '.cache/oracle' / capture / 'run' / f'{keep}.pkl.gz'
        kept = snapshot.restore(self.o, path)
        assert kept['source'] == sha(raw), 'the snapshot is of another week image'
        self.ks.box[:] = kept['extra']['script']
        self.meta, self.selections = kept['meta'], kept['selections']
        self.from_draw = w.draws - self.meta['draws_at_start']
        self.ks.draws = lambda: w.draws - self.meta['draws_at_start']
        self.first_event = len(w.events)
        self.given_before = set(self.ks.s['given'])
        w.screen_keys = self.unknown
        self.head = {'name': name, 'capture': capture, 'snapshot': keep, 'snapshot_sha256': sha(path.read_bytes()), 'start_image_sha256': sha(raw), 'from_draw': self.from_draw,
                     'state_at_snapshot': self.state(), 'squad_at_snapshot': self.ks._club(g)['squad'], 'injured_at_snapshot': self.injured()}
        self.capture = capture

    # -- reading ----------------------------------------------------------------------------------
    def draw(self):
        return self.o.w.draws - self.meta['draws_at_start']

    def state(self):
        g = self.o.g
        return {k: g.rd(at, n) for k, (at, n) in STATE.items()}

    def injured(self):
        g = self.o.g
        rows = g.far(0xD7BE)
        return [i for i in self.ks._club(g)['squad'] if i and g.mem(rows + 15 * i + 8, 1)[0] == 0]

    def mark(self, g, address):
        if len(self.marks) < 4000:
            self.marks.append([self.draw(), address, self.state(), self.ks._club(g)['squad'][:13]])

    def put(self, entries):
        """Append script entries (the given ones keep their indices)."""
        self.ks.script = self.ks.script + keyscript.check_script(entries)

    # -- hooks ------------------------------------------------------------------------------------
    def on_tick(self, g):
        if self.key_draw is not None:
            self.ticks_after += 1

    def on_draw(self, g):
        if self.limit and self.draw() - self.from_draw >= self.limit:
            raise Enough
        if not os.environ.get('T694_FULL') and self.name.startswith('keeper') and self.forked and self.draw() - self.key_draw >= AFTER_NOTICE:
            raise Enough

    def on_poll(self, g):
        if self.name.startswith('keeper') and not self.pressed and self.draw() >= 83000:
            self.intervene(g)
        if self.name.endswith('extra') and not self.pressed and not self.ks._queued(g) and self.ks.s['poll'] + 1 >= self.poll_at and g.rd(0xD0B8, 1):
            self.put([{'at': {'poll': 1}, 'key': 'R'}])
            self.pressed, self.key_draw = True, self.draw()
            self.head['state_at_key'] = self.state()

    def intervene(self, g):
        record = g.far(0xD7C2) + 62 * (g.rd(0xDCBA, 1) - 1)
        squad = self.ks._club(g)['squad']
        keeper = squad[0]
        at = g.far(0xD7BE) + 15 * keeper + 8
        self.pressed = True
        self.head['declared'] = {'draw': self.draw(), 'keeper': keeper, 'byte_8_before': g.mem(at, 1)[0], 'D6E2_before': g.rd(0xD6E2, 1), 'squad_before': squad}
        g.put(at, b'\0')
        g.put(g.DS * 16 + 0xD6E2, b'\x01')
        if self.name == 'keeper-bench':
            for place, ident in ((14, squad[17]), (18, squad[13])):
                g.put(record + 2 * (place - 1), ident.to_bytes(2, 'little'))
        self.head['declared']['squad_after'] = self.ks._club(g)['squad']

    def on_wait(self, g):
        if not self.ks.s['inside']['team'] or self.ks._queued(g) or self.plan is None:
            return
        keys, self.plan = self.plan, None
        if keys == 'change':                                # the keeper for the reserve keeper, or with none for the first fit player of the bench
            squad = self.ks._club(g)['squad']
            rows, p8 = g.far(0xD7BE), g.far(0xD7BA)
            row = lambda i: g.mem(rows + 15 * i, 15)
            fit = [k + 1 for k, i in enumerate(squad[:14]) if k >= 11 and i and 0 < row(i)[8] < 128 and not row(i)[11] & 0xA6]
            keepers = [k for k in fit if g.mem(p8 + 8 * squad[k - 1] + 6, 1)[0] == 0]
            p, q = squad.index(self.head['declared']['keeper']) + 1, (keepers or fit)[0]
            keys = ['space'] + ['Down'] * (p - 1) + ['Return'] + ['Down'] * (q - p) + ['Return', 'Esc']
            self.head['change'] = {'out_place': p, 'out_id': squad[p - 1], 'in_place': q, 'in_id': squad[q - 1], 'in_is_keeper': q in keepers}
        elif keys == 'swap':
            squad = self.ks._club(g)['squad']
            out = self.injured()[0]
            rows = g.far(0xD7BE)
            row = lambda i: g.mem(rows + 15 * i, 15)
            # the first substitute the original will take: fit (+8) and none of the bits 1B55:4F89 refuses in +0Bh
            p, q = squad.index(out) + 1, next(k + 1 for k, i in enumerate(squad) if k >= 11 and i and 0 < row(i)[8] < 128 and not row(i)[11] & 0xA6)
            keys = ['space'] + ['Down'] * (p - 1) + ['Return'] + ['Down'] * (q - p) + ['Return', 'Esc']
            self.head['swap'] = {'out_place': p, 'out_id': out, 'in_place': q, 'in_id': squad[q - 1]}
        n = self.ks.s['waits']['team']
        self.put([{'at': {'screen': 'team', 'n': n + 1 + k}, 'key': key} for k, key in enumerate(keys)])

    def on_wait_after(self, g):                             # what each key of a screen was given to (private)
        if self.forked and self.ks.s['inside']['team'] and len(self.trace) < 80:
            self.trace.append([self.draw(), self.ks._queued(g) and g.word_at(g.DS * 16 + keyscript.QUEUE), g.screen().text()])

    def on_notice(self, g):
        if g.image_address(g.stack_word(2), g.stack_word(0)) != '0AB9:6AFE':
            return
        self.marks.append([self.draw(), 'notice', self.state(), self.ks._club(g)['squad'][:13]])
        if not self.name.startswith('keeper') or self.forked or not self.pressed:
            return
        self.forked, self.key_draw = True, self.draw()
        self.head['notice'] = {'draw': self.draw(), 'state': self.state(), 'squad': self.ks._club(g)['squad'], 'private_text': g.screen().text()}
        if self.single:                                     # the full run: this process is the variant
            self.plan = 'change' if self.variant == 'change' else None
            return
        for variant in os.environ.get('T694_VARIANTS', ' '.join(VARIANTS[self.name])).split():
            pid = os.fork()
            if pid:
                print(variant, 'child status', os.waitpid(pid, 0)[1], flush=True)
                continue
            self.variant, self.pids = variant, []
            if variant == 'escape':
                self.put([{'at': {'notice': self.ks.s['notices'] + 1}, 'key': 'Esc'}])
            self.plan = 'change' if variant == 'change' else ['Esc'] * 3 if variant == 'screen-escape' else None
            return
        os._exit(0)

    def on_result(self, g):
        if self.name != 'result' or self.forked:
            return
        self.forked, self.key_draw = True, self.draw()
        self.head['result_screen'] = {'draw': self.draw(), 'state': self.state(), 'image_sha256': sha(self.o.image()), 'private_text': g.screen().text()}
        only = os.environ.get('T677_VARIANTS', 'none return-continue return-escape space').split()
        for variant, keys in (('none', ['n']), ('return-continue', ['Return', 'Return']), ('return-escape', ['Return', 'Escape']), ('space', ['space', 'Escape'])):
            if variant not in only:
                continue
            pid = os.fork()
            if pid:
                print(variant, 'child status', os.waitpid(pid, 0)[1], flush=True)
                continue
            self.variant, self.pids = variant, []
            self.result_keys, self.result_later = keys, keys[1:]
            self.second_key(g)
            g.first_press(keys[0])                          # read by 232A:099B at this instruction
            return
        os._exit(0)

    def second_key(self, g):
        """The answer to the key wait after the first key is this run's second key, whatever match.py would press there."""
        press = g.press

        def replaced(*names):
            if self.result_later:
                key = self.result_later.pop(0)
                self.result_pressed.append([self.draw(), key, list(names), g.screen().digest()])
                press(key)
            else:
                press(*names)
        g.press = replaced
        g.first_press = press

    def unknown(self, sc, text, hi):
        self.screens_seen.append([self.draw(), 'unknown', text])
        if len(self.screens_seen) > 12:
            raise Enough                                    # an unexpected screen that keys do not leave
        return ['space'] if len(self.screens_seen) < 3 else ['Escape']

    # -- the run ----------------------------------------------------------------------------------
    def play(self):
        import snapshot
        stopped = None
        try:
            if self.resumable():
                import resume
                img, info = resume.play(self.o, self.resume_path(), self.selections, self.meta['start'], self.kept_state)
            else:
                img, info = snapshot.play_on(self.o, self.selections, self.meta['start'])
        except Enough:
            img, info, stopped = self.o.image(), None, 'limit'
        except Exception as error:
            img, info, stopped = self.o.image(), None, f'{type(error).__name__}: {error}'
        self.write(img, info, stopped)

    KEPT = ('head', 'marks', 'screens_seen', 'forked', 'pressed', 'key_draw', 'ticks_after', 'given_before', 'first_event', 'from_draw', 'variant', 'plan', 'trace', 'poll_at')

    def resumable(self):
        return not self.limit and (self.name.endswith('extra') or self.single)

    def resume_path(self):
        return OUT / f'resume-{self.name}-{self.variant}.pkl.gz'

    def kept_state(self):
        return {'script': self.ks.box, 'entries': self.ks.script, 'meta': self.meta, 'selections': self.selections, 'mine': {k: getattr(self, k, None) for k in self.KEPT}}

    def resume(self):
        """Go on from this run's own snapshot, if it left one."""
        import snapshot
        if not self.resume_path().exists():
            return False
        kept = snapshot.restore(self.o, self.resume_path())
        self.ks.box[:], self.ks.script = kept['script'], kept['entries']
        self.meta.update(kept['meta'])
        self.selections[:] = kept['selections']
        for key, value in kept['mine'].items():
            setattr(self, key, value)
        self.o.w.screen_keys = self.unknown
        print('resumed at draw', self.draw(), flush=True)
        return True

    def sequence(self, first):
        return [[list(e['callers'][:6]), e['n'], e['value']] for e in self.o.w.events[first:] if e['kind'] == 'draw']

    def screens(self, first):
        out, draws = [], 0
        for e in self.o.w.events[first:]:
            if e['kind'] == 'draw':
                draws += 1
            elif e['kind'] in ('screen', 'delay'):
                out.append([self.from_draw + draws, e['kind'], e.get('action'), e['digest']])
        return out

    def write(self, img, info, stopped):
        ks = self.ks
        rows = [ks.s['given'][k] for k in sorted(ks.s['given'], key=int) if k not in self.given_before]
        doc = dict(self.head, variant=self.variant, stopped=stopped, keys=rows, draws=self.draw(), sequence=self.sequence(self.first_event), screens=self.screens(self.first_event),
                   marks=self.marks, unknown_screens=self.screens_seen, state_at_end=self.state(), squad_at_end=ks._club(self.o.g)['squad'], injured_at_end=self.injured(), ticks_after_key=self.ticks_after,
                   image_sha256=sha(img), info=info, result_keys=getattr(self, 'result_keys', None), trace=self.trace, result_pressed=self.result_pressed)
        OUT.mkdir(parents=True, exist_ok=True)
        stem = f'{self.name}-{self.variant}' + ('-full' if os.environ.get('T694_FULL') else '') + ('-smoke' if self.limit else '')
        (OUT / f'{stem}.1-0').write_bytes(img)
        with gzip.open(OUT / f'{stem}.json.gz', 'wt') as f:
            json.dump(doc, f)
        print(stem, 'draws', doc['draws'], 'image', doc['image_sha256'][:8], 'stopped', stopped, 'keys', [(r['key'], r['draws_before'], r.get('taken')) for r in rows], flush=True)

    def next_week(self, draws=4000):
        """The week after, in the same game: its first `draws` draws of the match, with the flags R set and whether match ticks run."""
        g, w = self.o.g, self.o.w
        image_end = sha(self.o.image())
        ticks = {'count': 0, 'first': None, 'first_draw': None}
        base = w.draws

        def tick(g_):
            ticks['count'] += 1
            if ticks['first'] is None:
                ticks['first'], ticks['first_draw'] = self.state(), w.draws - base

        def stop(g_):
            if ticks['first'] is not None and w.draws - base - ticks['first_draw'] >= draws:
                raise Enough
        g.code_hook('0AB9:7A02', tick)
        g.code_hook('24BC:0CFD', stop)
        self.key_draw, self.limit, self.ks.script = None, None, self.ks.script[:0]
        self.ks.box[0]['open'] = []
        self.ks.script, self.ks.box[0]['given'] = [], {}
        stopped = None
        first = len(w.events)
        try:
            self.o.week()
            stopped = 'the week ended'
        except Enough:
            stopped = 'limit'
        except Exception as error:
            stopped = f'{type(error).__name__}: {error}'
        doc = {'after_image_sha256': image_end, 'stopped': stopped, 'match_ticks': ticks['count'], 'state_at_first_tick': ticks['first'], 'draws': w.draws - base,
               'state_at_stop': self.state(), 'sequence': self.sequence(first)}
        with gzip.open(OUT / f'{self.name}-next-week.json.gz', 'wt') as f:
            json.dump(doc, f)
        print(self.name, 'next week:', stopped, 'ticks', ticks['count'], 'first', ticks['first'], flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('name', choices=sorted(PROBES))
    ap.add_argument('--lock-held', action='store_true')
    ap.add_argument('--draws', type=int)
    a = ap.parse_args()
    if not a.lock_held:
        lock = open(ROOT / '.cache/capture.lock', 'w')
        fcntl.flock(lock, fcntl.LOCK_EX)
    probe = Probe(a.name, a.draws)
    if a.name.endswith('extra'):
        probe.poll_at = probe.ks.s['poll'] + 400
    if os.environ.get('T694_FULL') and a.name.startswith('keeper'):
        # the full run of one variant: no fork, so that it can be resumed from its own snapshot
        (probe.variant,) = os.environ['T694_VARIANTS'].split()
        probe.single = True
    probe.resume()
    probe.play()


if __name__ == '__main__':
    main()
