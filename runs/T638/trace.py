#!/usr/bin/env python3
"""T638: run A's week played again with observe-only hooks on the shoot-out: every draw from 236,000 to the shoot-out's end, the machine's state at each kick, the maps 0AB9:6F98 reads, its refusals
between kicks 1 and 2, and the order screen's keys. Run A left no snapshot (a finished week removes it), so the week is played from T619's week-40 image; this run keeps one at 235,000 draws.

    setsid nohup python3 -B runs/T638/trace.py >> .cache/oracle/T638/trace.log 2>&1 &

At the shoot-out's end it checks the draws so far against run A's private capture and writes runs/T638/shootout-A-r0001.json (committed and pushed); at the week's end it writes
runs/T638/shootout-A-end-r0001.json (the whole draw sequence and the image against run A's record). Takes .cache/capture.lock. Records hold digests, counts and decoded values (rule 14).
"""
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
OUT = ROOT / '.cache/oracle/T638/trace'
KEEP_AT, FROM = 235_000, 236_000
TRAILER = 'Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01DzM9LMc4Zj5Fr1odGcbuzL'
POINTS, KICKS, STATES, REFUSALS, STEPS, FLAGS = [], [], [], [], [], []       # carried over a snapshot


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


spec = importlib.util.spec_from_file_location('t638_launcher', HERE / 'match.py')
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)


def screen_keys(sc, text, highlighted):
    return launcher.screen_keys(sc, text, highlighted)


def chain_of(events):
    return [(list(e['callers'][:6]), e['n']) for e in events if e['kind'] == 'draw']


def publish(name, doc, message):
    path = HERE / name
    assert not path.exists(), f'{name} exists: records are not overwritten'
    path.write_text(json.dumps(doc, separators=(',', ':')) + '\n')
    subprocess.run(['git', 'add', str(path.relative_to(ROOT))], cwd=ROOT, check=True)
    subprocess.run(['git', 'commit', '-qm', f'T638: {message}\n\n{TRAILER}', '--', str(path.relative_to(ROOT))], cwd=ROOT, check=True)
    for wait in (5, 15, 45, 0):
        if subprocess.run(['git', 'push', '-q'], cwd=ROOT).returncode == 0:
            return
        time.sleep(wait)


def install(o, base):
    w, g = o.w, o.w.g
    draws = lambda: w.draws - base

    def flags():
        if not FLAGS:
            FLAGS.append({'in8434': False, 'kick': 0, 'tick_due': False, 'last_tick': None})
        return FLAGS[0]

    def maps():
        out = {}
        for name, pointer in (('D08A', 0xD08A), ('D092', 0xD092)):
            out[name] = g.mem(g.rd(pointer + 2) * 16 + g.rd(pointer), 4000)
        return out

    def records():
        return [(i, g.mem(g.DS * 16 + 0xCCEF + 0x19 * i, 0x19)) for i in range(26)]

    def snap(at, held=None):
        """One reading of the two 80 x 25 maps: digests; the cells the 26 scene records stand on, decoded; of every other cell only whether its character is in the set DS:0D36."""
        held = held or {'draw': draws(), 'maps': maps(), 'records': records(), 'set': g.mem(g.DS * 16 + 0xD36, 32)}
        stood = {}
        for i, rec in held['records']:
            row, col = 14 + int.from_bytes(rec[0:1], 'little', signed=True), 39 + int.from_bytes(rec[1:2], 'little', signed=True)
            stood.setdefault((row, col), []).append(i)
        point = {'at': at, 'draw': held['draw'], 'D0C4_D0C5': None, 'records': [{'slot': i, 'x': int.from_bytes(r[0:1], 'little', signed=True), 'y': int.from_bytes(r[1:2], 'little', signed=True),
                                                                        'index': r[7], 'id': r[0xE] | r[0xF] << 8} for i, r in held['records']]}
        for name, raw in held['maps'].items():
            cells, bits = [], bytearray(250)
            for n in range(2000):
                ch, attr = raw[2 * n], raw[2 * n + 1]
                if (n // 80, n % 80) in stood:
                    cells.append({'row': n // 80, 'col': n % 80, 'slots': stood[(n // 80, n % 80)], 'char': ch, 'attr': attr})
                elif held['set'][ch >> 3] >> (ch & 7) & 1:
                    bits[n >> 3] |= 1 << (n & 7)
            point[name] = {'sha256': sha(raw), 'record_cells': cells, 'other_cells_in_set_bits_hex': bits.hex()}
        POINTS.append(point)

    def state(at):
        ds = g.DS * 16
        STATES.append({'at': at, 'kick': flags()['kick'], 'draw': draws(), 'data_segment_sha256': sha(g.mem(ds, 0x10000)),
                       **{f'{a:04X}': g.rd(a, 1) for a in (0xD0A1, 0xD0AC, 0xD0AD, 0xD0B7, 0xD0B8, 0xD0B9, 0xCF53, 0xD09F, 0xD0A0, 0xD0C0)},
                       'CF51': g.rd(0xCF51), 'speed_D7D2_2': g.mem(g.far(0xD7D2) + 2, 1)[0], 'D0C4_D0C5': [g.rd(0xD0C4, 1), g.rd(0xD0C5, 1)]})

    def start(g_):
        flags()['in8434'] = True
        launcher.SHOOTOUT.append({'at': 'shootout-start', 'draw': w.draws})
        if flags()['last_tick']:
            snap('last-tick-before-8434', flags()['last_tick'])
        flags()['last_tick'] = None

    def end(g_):
        if not flags()['in8434']:
            return
        flags()['in8434'] = False
        launcher.SHOOTOUT.append({'at': 'shootout-end', 'draw': w.draws})
        finish()

    def finish():
        events = [e for e in w.events[FLAGS[0]['start']:]]
        got = chain_of(events)
        kept = json.load(gzip.open(ROOT / '.cache/oracle/T638/A/match.json.gz', 'rt'))
        want = [(kept['chains'][i], n) for i, n in kept['draw_chain_n']][:len(got)]
        same = got == want
        all_draws = [e for e in events if e['kind'] == 'draw']
        screens = [[e['draws'] - base, e.get('action'), e['digest']] for e in events if e['kind'] == 'screen' and e['draws'] - base >= FROM]
        doc = {'schema': 'shootout-trace/1', 'run': 'A', 'draws_so_far': len(got), 'equals_run_A_draw_sequence_so_far': same,
               'prefix_sha256': sha(json.dumps(got, separators=(',', ':')).encode()), 'draw_fields': ['number', 'range', 'value', 'seed_before', 'call_chain'],
               'draws': [[k, e['n'], e['value'], e['seed_before'], e['callers'][:6]] for k, e in enumerate(all_draws) if k >= FROM],
               'kicks': KICKS, 'states': STATES, 'screen_keys': screens, 'points': POINTS, 'refusals_between_kicks_1_and_2': REFUSALS}
        (OUT / 'trace.json').write_text(json.dumps(doc))
        publish('shootout-A-r0001.json', doc, "run A's shoot-out traced" + ('' if same else ' (THE DRAWS DIFFER)'))
        print('trace pushed; equal so far:', same, len(got), flush=True)

    def at_8354(g_):
        f = flags()
        f['kick'] += 1
        state('8354')

    def at_57E3(g_):
        if flags()['in8434'] and flags()['kick']:
            state('57E3')
            flags()['tick_due'] = True

    def set_up(g_):                                  # 0AB9:83A5: the taker's slot is on the stack under the 0x0A
        f = flags()
        slot = g.stack_word(2) & 0xFF
        rec = g.DS * 16 + 0xCCEF + 0x19 * slot
        side = 1 if slot < 12 else 0
        KICKS.append({'kick': f['kick'], 'draw': draws(), 'slot': slot, 'id': g.word_at(rec + 0xE), 'side': side, 'club': g.rd(0xD6E4 + 2 * side)})
        if f['kick'] <= 3:
            snap(f"set-up-of-kick-{f['kick']}-83A5")

    def tick(g_):
        f = flags()
        if f['in8434']:
            if f['tick_due']:
                f['tick_due'] = False
                state('first-tick')
            if f['kick'] == 1:
                snap(f"tick-{sum(p['at'].startswith('tick-') for p in POINTS) + 1}-of-kick-1")
        elif draws() >= KEEP_AT:
            f['last_tick'] = {'draw': draws(), 'maps': maps(), 'records': records(), 'set': g.mem(g.DS * 16 + 0xD36, 32)}

    def refused(g_):                                 # 0AB9:70C5 in 6F98: the step is refused
        f = flags()
        if not (f['in8434'] and f['kick'] == 1):
            return
        ss = g.reg('ss') * 16
        outer = g.word_at(ss + ((g.reg('bp') + 4) & 0xFFFF))
        frame = g.word_at(ss + ((outer + 4) & 0xFFFF))
        off, seg = g.word_at(ss + ((frame + 6) & 0xFFFF)), g.word_at(ss + ((frame + 8) & 0xFFFF))
        rec = g.mem(seg * 16 + off, 0x19)
        x, y = int.from_bytes(rec[0:1], 'little', signed=True), int.from_bytes(rec[1:2], 'little', signed=True)
        offset = 0x90E + 160 * x + 2 * y
        base_map = g.rd(0xD08A + 2) * 16 + g.rd(0xD08A)
        inside = 0 <= offset - 0 < 4000
        char = g.mem(base_map + offset, 1)[0] if inside else None
        in_set = bool(char is not None and g.mem(g.DS * 16 + 0xD36 + (char >> 3), 1)[0] >> (char & 7) & 1)
        REFUSALS.append({'draw': draws(), 'index': rec[7], 'id': rec[0xE] | rec[0xF] << 8, 'code': rec[0x10], 'target_x': x, 'target_y': y, 'row': 14 + x, 'col': 39 + y, 'char': char,
                         'char_in_set': in_set, 'ticks_so_far': sum(p['at'].startswith('tick-') for p in POINTS)})

    g.code_hook('0AB9:8434', start)
    g.code_hook('0AB9:E101', end)
    g.code_hook('0AB9:8354', at_8354)
    g.code_hook('0AB9:57E3', at_57E3)
    g.code_hook('0AB9:83A5', set_up)
    g.code_hook('0AB9:7A02', tick)
    g.code_hook('0AB9:70C5', refused)
    for address, at in (('0AB9:84E5', 'after-the-order-screens'), ('0AB9:84E8', 'DA41-returned')):
        g.code_hook(address, lambda g_, at=at: snap(at))
    return flags


def main():
    import oracle
    import configuration as cfg
    import snapshot
    import scorers
    OUT.mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    (image,) = (ROOT / '.cache/oracle/T619/images').glob('week-40-*.1-0')
    raw = image.read_bytes()
    o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
    cfg.set_watch(o, 1)
    base = o.w.draws
    flags = install(o, base)
    o.w.screen_keys = screen_keys
    start = len(o.w.events)
    flags()['start'] = start
    path, keep = OUT / 'snapshot.pkl.gz', OUT / 'keep.pkl.gz'
    nxt = [time.monotonic() + 900]

    def due():
        return time.monotonic() >= nxt[0] or (not keep.exists() and o.w.draws - base >= KEEP_AT)

    def after():
        nxt[0] = time.monotonic() + 900
        if not keep.exists() and o.w.draws - base >= KEEP_AT:
            shutil.copy(path, keep)
            print('kept a snapshot at', o.w.draws - base, flush=True)

    img, info, meta = snapshot.run_week(o, path, {}, {}, extra={'points': POINTS, 'kicks': KICKS, 'states': STATES, 'refusals': REFUSALS, 'flags': FLAGS, 'shootout': launcher.SHOOTOUT},
                                        source=sha(raw), due=due, after=after)
    record = json.loads((HERE / 'run-A-r0001.json').read_text())
    got = chain_of(o.w.events[meta['start']:])
    digest = sha(json.dumps([(c, n) for c, n in got], separators=(',', ':')).encode())
    (OUT / 'image.1-0').write_bytes(img)
    publish('shootout-A-end-r0001.json', {'run': 'A', 'draws': len(got), 'draw_sequence_sha256': digest, 'image_sha256': sha(img), 'resumed_at': meta['resumed_at'],
                                          'equals_run_A': [len(got) == record['draws'], digest == record['draw_sequence_sha256'], sha(img) == record['image_sha256']]},
            "run A's traced replay ends")
    print('end', len(got), digest == record['draw_sequence_sha256'], sha(img) == record['image_sha256'], flush=True)


if __name__ == '__main__':
    main()
