#!/usr/bin/env python3
"""T656: week 18 watched from T619's week-17 image (the second shoot-out recording), as runs/T638/match.py's runs, with three things more: a snapshot kept at each entry of 7E73, 7EBE and 8434 and the
last periodic one (none is deleted when the week ends), every draw with its value in the private capture, and the kicks taken from the set-up at 83A5, with the draws of set-up, shot and return and, for each
set-up, the cells `6F98` reads and the steps it refuses.

    python3 runs/T656/match.py [--lock-held] [--draws N]     N: a smoke run (no output kept)

Writes .cache/oracle/T656/match.json.gz, image.1-0 and the snapshots (private). Keys as T638: none in a timed delay, Return at the kick order, Escape on the squad screen of a shoot-out only (F392).
"""
import argparse
import fcntl
import gzip
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data'), str(ROOT / 'runs/T478')]
POLICY = 'first-eligible-remaining-v2'
START_WEEK, WATCHED = 17, 18
OUT = ROOT / '.cache/oracle/T656'
# carried over a snapshot: the events of the tie and the shoot-out, the pitch readings, the refused steps, the state flags
SHOOTOUT, PITCH, REFUSALS, FLAGS = [], [], [], []
ENTRIES = {'0AB9:7E73': '7E73', '0AB9:7EBE': '7EBE', '0AB9:8434': '8434'}
DUE = []        # entries waiting for their snapshot at the next slice


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


spec = importlib.util.spec_from_file_location('t656_t638_match', ROOT / 'runs/T638/match.py')
t638 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t638)


def screen_keys(sc, text, highlighted):
    started = any(e['at'] == '8434' for e in SHOOTOUT) and not any(e['at'] == 'shootout-end' for e in SHOOTOUT)
    return ['Escape'] if started and t638.squad_screen(text) else None


def tie_hooks(week):
    g = week.g

    def flags():
        if not FLAGS:
            FLAGS.append({'in8434': False, 'kick': 0, 'base': 0})
        return FLAGS[0]

    def draw():
        return week.draws - flags()['base']

    def counts():
        return [g.rd(0xD0C4, 1), g.rd(0xD0C5, 1)]

    def entry(name):
        def fn(g_):
            SHOOTOUT.append({'at': name, 'draw': draw(), 'D0C4_D0C5': counts(), 'clubs': [g.rd(0xD6E4), g.rd(0xD6E6)]})
            DUE.append(name)
            if name == '8434':
                flags()['in8434'] = True
        return fn

    def mark(name):
        def fn(g_):
            SHOOTOUT.append({'at': name, 'draw': draw(), 'D0C4_D0C5': counts()})
        return fn

    def shootout_end(g_):
        if flags()['in8434']:
            flags()['in8434'] = False
            SHOOTOUT.append({'at': 'shootout-end', 'draw': draw(), 'D0C4_D0C5': counts()})

    def pitch(at):
        """The cells 6F98 reads (the screen at DS:D08A): a digest, the cells the 26 scene records stand on, and of every other cell only whether its character is in the set DS:0D36."""
        raw = g.mem(g.rd(0xD08A + 2) * 16 + g.rd(0xD08A), 4000)
        refused = g.mem(g.DS * 16 + 0xD36, 32)
        records = [(i, g.mem(g.DS * 16 + 0xCCEF + 0x19 * i, 0x19)) for i in range(26)]
        stood = {}
        for i, r in records:
            row, col = 14 + int.from_bytes(r[0:1], 'little', signed=True), 39 + int.from_bytes(r[1:2], 'little', signed=True)
            stood.setdefault((row, col), []).append(i)
        cells, bits = [], bytearray(250)
        for n in range(2000):
            ch = raw[2 * n]
            if (n // 80, n % 80) in stood:
                cells.append({'row': n // 80, 'col': n % 80, 'slots': stood[(n // 80, n % 80)], 'char': ch, 'attr': raw[2 * n + 1]})
            elif refused[ch >> 3] >> (ch & 7) & 1:
                bits[n >> 3] |= 1 << (n & 7)
        PITCH.append({'at': at, 'draw': draw(), 'sha256': sha(raw), 'record_cells': cells, 'other_cells_in_set_bits_hex': bits.hex(),
                      'records': [{'slot': i, 'x': int.from_bytes(r[0:1], 'little', signed=True), 'y': int.from_bytes(r[1:2], 'little', signed=True), 'index': r[7], 'id': r[0xE] | r[0xF] << 8} for i, r in records]})

    def set_up(g_):                                      # 83A5: the taker's slot is on the stack under the 0x0A
        f = flags()
        f['kick'] += 1
        slot = g.stack_word(2) & 0xFF
        ident = g.word_at(g.DS * 16 + 0xCCEF + 0x19 * slot + 0xE)
        side = 1 if slot < 12 else 0
        SHOOTOUT.append({'at': 'set-up', 'draw': draw(), 'kick': f['kick'], 'slot': slot, 'id': ident, 'side': side, 'club': g.rd(0xD6E4 + 2 * side), 'before': counts()})
        pitch(f"set-up-of-kick-{f['kick']}")

    def shot(g_):                                        # 54E2: the ball at the goal line
        if flags()['in8434']:
            SHOOTOUT.append({'at': 'shot', 'draw': draw(), 'kick': flags()['kick'], 'actor': g.rd(0xD09F, 1)})

    def returned(g_):                                    # 841E: 8354 is over
        if flags()['in8434']:
            SHOOTOUT.append({'at': 'return', 'draw': draw(), 'kick': flags()['kick'], 'D0C4_D0C5': counts()})

    def refused_step(g_):                                # 70C5 in 6F98
        if not flags()['in8434']:
            return
        ss = g.reg('ss') * 16
        outer = g.word_at(ss + ((g.reg('bp') + 4) & 0xFFFF))
        frame = g.word_at(ss + ((outer + 4) & 0xFFFF))
        off, seg = g.word_at(ss + ((frame + 6) & 0xFFFF)), g.word_at(ss + ((frame + 8) & 0xFFFF))
        rec = g.mem(seg * 16 + off, 0x19)
        x, y = int.from_bytes(rec[0:1], 'little', signed=True), int.from_bytes(rec[1:2], 'little', signed=True)
        offset = 0x90E + 160 * x + 2 * y
        char = g.mem(g.rd(0xD08A + 2) * 16 + g.rd(0xD08A) + offset, 1)[0] if 0 <= offset < 4000 else None
        REFUSALS.append({'draw': draw(), 'kick': flags()['kick'], 'index': rec[7], 'id': rec[0xE] | rec[0xF] << 8, 'code': rec[0x10], 'row': 14 + x, 'col': 39 + y, 'char': char,
                         'char_in_set': bool(char is not None and g.mem(g.DS * 16 + 0xD36 + (char >> 3), 1)[0] >> (char & 7) & 1)})

    for address, name in ENTRIES.items():
        g.code_hook(address, entry(name))
    for address, name in (('0AB9:E0AC', 'd904-first'), ('0AB9:E0F7', 'd904-second')):
        g.code_hook(address, mark(name))
    g.code_hook('0AB9:E101', shootout_end)
    g.code_hook('0AB9:83A5', set_up)
    g.code_hook('0AB9:54E2', shot)
    g.code_hook('0AB9:841E', returned)
    g.code_hook('0AB9:70C5', refused_step)
    return flags


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lock-held', action='store_true')
    ap.add_argument('--draws', type=int)
    a = ap.parse_args()
    import oracle
    import configuration as cfg
    import shots
    import scorers
    import snapshot
    gspec = importlib.util.spec_from_file_location('t656_goallist', ROOT / 'runs/T494/goallist.py')
    goallist = importlib.util.module_from_spec(gspec)
    gspec.loader.exec_module(goallist)
    files = ('runtime/emul/match.py', 'runtime/emul/guest.py', 'runtime/emul/oracle.py', 'runs/T656/match.py')
    harness = {name: {'commit': subprocess.run(['git', 'log', '-1', '--format=%H', '--', name], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip(),
                      'sha256': hashlib.sha256((ROOT / name).read_bytes()).hexdigest()} for name in files}
    out = OUT if not a.draws else OUT / 'smoke'
    if not a.lock_held:
        lock = open(ROOT / '.cache/capture.lock', 'w')
        fcntl.flock(lock, fcntl.LOCK_EX)
    out.mkdir(parents=True, exist_ok=True)
    (image,) = (ROOT / '.cache/oracle/T619/images').glob(f'week-{START_WEEK:02d}-*.1-0')
    raw = image.read_bytes()
    assert sha(raw) == json.loads((ROOT / f'runs/T619/weeks/week-{START_WEEK:02d}-r0001.json').read_text())['entry']['image_sha256'], 'not the image of the week record'
    club = scorers.block(raw, 'DS:DCBA')[0]
    week = raw[144042]
    o = oracle.Oracle(raw, team_policy=POLICY)
    setting = cfg.set_watch(o, 1)
    ranges, state = {}, {}
    rows = shots.install(o.w, ranges, state)
    goal_lists, last_tick = [], []
    goal_list = goallist.hooks(o.w, club, goal_lists, last_tick)
    flags = tie_hooks(o.w)
    flags()['base'] = o.w.draws
    o.w.screen_keys = screen_keys
    if a.draws:
        class Enough(Exception):
            pass

        def stop(g):
            if o.w.draws - o.draws_before >= a.draws:
                raise Enough
        o.w.g.code_hook('24BC:0CFD', stop)
    path = out / 'snapshot.pkl.gz'
    nxt = [time.monotonic() + 900]

    def due():
        return bool(DUE) or time.monotonic() >= nxt[0]

    def after():
        if DUE:
            name = DUE.pop(0)
            if not (out / f'keep-{name}.pkl.gz').exists():
                shutil.copy(path, out / f'keep-{name}.pkl.gz')
                print('kept a snapshot at', name, o.w.draws - flags()['base'], flush=True)
            DUE.clear()
        nxt[0] = time.monotonic() + 900
        shutil.copy(path, out / 'last-periodic.pkl.gz')

    try:
        img, info, meta = snapshot.run_week(o, path, ranges, state, extra={'goal_lists': goal_lists, 'last_tick': last_tick, 'shootout': SHOOTOUT, 'pitch': PITCH, 'refusals': REFUSALS, 'flags': FLAGS},
                                            source=sha(raw), due=due, after=after)
    except Exception as error:
        if a.draws and type(error).__name__ == 'Enough':
            print('smoke ok:', o.w.draws - o.draws_before, 'draws,', len(rows), 'rows', flush=True)
            return
        print('STOPPED', type(error).__name__, error, 'at draw', o.w.draws - flags()['base'], flush=True)
        print(o.w.g.screen().text(), flush=True)
        (out / 'stopped.json').write_text(json.dumps({'type': type(error).__name__, 'message': str(error), 'draws': o.w.draws - flags()['base'], 'screen': o.w.g.screen().text(), 'shootout': SHOOTOUT}))
        raise
    start, base = meta['start'], meta['draws_at_start']
    goal_lists.extend(last_tick)
    goal_list(o.w.g, 'week-end')
    for reading in goal_lists:
        reading['draw'] -= base
        for side in reading['sides']:
            for entry in side['entries']:
                if 0 < entry['id'] * 8 + 8 <= len(scorers.block(img, '[DS:D7BA]')):
                    entry.update(scorers.player(img, entry['id']))
    chains, draws, screens, delays = {}, [], [], []
    for e in o.w.events[start:]:
        if e['kind'] == 'draw':
            draws.append([chains.setdefault(tuple(e['callers'][:6]), len(chains)), e['n'], e['value']])
        elif e['kind'] == 'screen':
            screens.append([len(draws), e.get('action'), e['digest']])
        elif e['kind'] == 'delay':
            delays.append([len(draws), e['digest']])
    score = scorers.block(img, '[DS:D7CE]')[58 * (club - 1) + week]
    calendar = list(scorers.block(raw, '[DS:D7CA]')[174 * (club - 1) + 3 * week:174 * (club - 1) + 3 * week + 3])
    eleven = [dict(place=p, id=i, **scorers.player(img, i)) for p, i in scorers.places(img, club)[:11]]
    cal = lambda b, c: list(scorers.block(b, '[DS:D7CA]')[174 * (c - 1) + 3 * week:174 * (c - 1) + 3 * week + 3])
    tie_clubs = next((e['clubs'] for e in SHOOTOUT if 'clubs' in e), [])
    doc = {'week': WATCHED, 'start_week': START_WEEK, 'start_image_sha256': sha(raw), 'club': club, 'week_before': week, 'week_after': info['week'], 'calendar_entry': calendar,
           'tie_calendar': {str(c): {'before': cal(raw, c), 'after': cal(img, c)} for c in tie_clubs},
           'eleven': eleven, 'draws': len(draws), 'chains': [list(c) for c in chains], 'draw_chain_n_value': draws, 'result_byte': score, 'goals_for': score & 0xF, 'goals_against': score >> 4,
           'image_sha256': info['image_sha256'], 'team_selections': info['team_selections'], 'key_waits': info['key_waits'], 'actions': info['actions'], 'screens': screens, 'delays': delays,
           'goal_lists': goal_lists, 'shootout': SHOOTOUT, 'pitch': PITCH, 'refusals': REFUSALS, 'harness': harness, 'setting': {k: setting[k] for k in ('setting', 'want', 'before', 'before_sha256')},
           'policy': POLICY, 'rows': [dict(r, draw=r['draw'] - base) for r in rows], 'range_215D': ranges, 'seconds': meta['seconds'], 'resumed_at': meta['resumed_at']}
    (out / 'image.1-0').write_bytes(img)
    with gzip.open(out / 'match.json.gz', 'wt') as f:
        json.dump(doc, f)
    print('done', len(draws), info['image_sha256'], doc['seconds'], flush=True)


if __name__ == '__main__':
    main()
