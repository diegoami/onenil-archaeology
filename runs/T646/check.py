#!/usr/bin/env python3
"""T646 (F641): the screens recorded from a watched match against F638's model, from the recorded memory values.

    python3 runs/T646/check.py --check     no original file and no emulator: the records and the committed listings

For every window: the screen before a call, the model (`runs/T643/model.py` through `replay.py`) on the values the
call read, and the screen the original left, cell by cell; the officials' characters and the linesmen's columns; the
order of the drawing calls against F638 §7; the week's draws and image against `runs/T160/chain-r0001.jsonl`; and
no printed cell of a record is a cell of the view's stored screens at the same place (rule 14)."""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


REPLAY = _load('t646_check_replay', HERE / 'replay.py')
T643 = _load('t646_check_t643', ROOT / 'runs/T643/check.py')
DATA, WALK = T643.DATA, T643.ORACLE.walk_block
CELLS = {at: [c for c, _, _ in WALK(DATA, at)[2]] for at in REPLAY.VIEW}
STORED = {}
for _at in REPLAY.VIEW:
    for _cell, _code, _attribute in WALK(DATA, _at)[2]:
        STORED.setdefault(_cell, set()).add((_code, _attribute))
ORDER = list(DATA[0x0B18:0x0B18 + 22])                     # the slots in the order of the turns
LINESMEN_AND_REFEREE = (0xCF2E, 0xCF35, 0xCF3C)
CHAIN = ROOT / 'runs/T160/chain-r0001.jsonl'


def recorded_week():
    for line in CHAIN.read_text().splitlines():
        row = json.loads(line)
        if row.get('from') == 'One-Nil96/SAVE1.1-0':
            return row['weeks'][0]
    raise ValueError('the chain holds no week of the shipped save')


def summaries():
    return [json.loads(path.read_text()) for path in sorted(HERE.glob('summary-r*.json'))]


def loaded(files):
    """The windows of a summary's {kind: file}, one a file, under the file's own window name."""
    records = [json.loads((HERE / file).read_text()) for file in sorted(set(files.values()))]
    return {record['window']: record for record in records}


def latest():
    """(the summary of the latest whole week of the shipped save, {window name: window}); a later run that stopped at
    a card (another save) adds its windows as `card <name>`, with its summary under `card_runs`."""
    all_ = summaries()
    summary = [s for s in all_ if not s.get('save')][-1]
    windows = loaded(summary['windows'])
    summary['card_runs'] = [s for s in all_ if s.get('save')]
    for run in summary['card_runs']:
        windows.update({f'card {name}': w for name, w in loaded(run['windows']).items()})
    return summary, windows


def prefix_problems(run):
    """A run stopped before its week's end: its shot rows and its screens up to there are the recorded week's."""
    record = json.loads((ROOT / run['recorded_week']).read_text())
    out = []
    for key in ('rows', 'screens'):
        mine, theirs = run[key], [r for r in record[key] if (r['draw'] if key == 'rows' else r[0]) < run['draws']]
        if not mine or mine[:len(theirs)] != theirs or len(mine) < len(theirs) or mine != record[key][:len(mine)]:
            out.append(f'{run["save"]}: the {key} up to draw {run["draws"]} are not the recorded week\'s')
    return out


def replay(window, model=None):
    """The differences between the original and the model in one window: a list of dicts."""
    model = model or REPLAY.Model(DATA, CELLS)
    out = []
    screen = REPLAY.unpacked(window['screen'])
    background = REPLAY.unpacked(window['background'])
    shown = False                                          # `DA41`'s view still has to be copied to the screen
    for i, call in enumerate(window['calls']):
        name, mem = call['f'], call['m']

        def differ(what, **more):
            out.append(dict(call=i, f=name, tick=call['tick'], what=what, **more))

        if name in ('033E', '760C'):
            expected = model.official_glyphs(mem) if name == '033E' else model.linesmen(mem)
            if expected != call['after']:
                differ('memory', model=expected, original=call['after'])
            continue
        screen = REPLAY.change(screen, call.get('between', []))
        if call.get('between'):
            if shown:
                shown = False
                wrong = REPLAY.differences(bytes(background), bytes(screen))
                if wrong:
                    differ('the view as copied to the screen', cells=wrong)
            else:
                differ('the screen changed outside the drawing calls', cells=call['between'])
        if name == 'DA41':
            drawn = model.board(mem)
            background = REPLAY.unpacked(call['background'])
            wrong = REPLAY.differences(bytes(drawn), bytes(background))
            if wrong:
                differ('cells', cells=wrong)
            shown = True
            continue
        drawn, left = model.apply(name, mem, screen, background)
        screen = REPLAY.change(screen, call['diff'])
        wrong = REPLAY.differences(bytes(drawn), bytes(screen))
        if wrong:
            differ('cells', cells=wrong)
        if left is not None and left != call['after']:
            differ('memory', model=left, original=call['after'])
    return out


def turns(window):
    """The window's ticks against F638 §7: (differences, {turns, own player drawn, ...})."""
    out, counts = [], {'whole_ticks': 0, 'turns': 0, 'own_player_drawn': 0, 'loose_ball_moves': 0, 'clock_steps': 0}
    ticks = {}
    for call in window['calls']:
        if call['tick']:
            ticks.setdefault(call['tick'], []).append(call)
    for tick, calls in ticks.items():
        def differ(what):
            out.append({'tick': tick, 'what': what})

        draws = [c for c in calls if c['f'] not in ('033E', '760C')]
        segments, segment = [], []
        for call in draws:
            segment.append(call)
            if call['f'] == '78B7':
                segments.append(segment)
                segment = []
        if len(segments) != 22:
            differ(f'{len(segments)} turns, not 22')
            continue
        counts['whole_ticks'] += 1
        for slot, part in zip(ORDER, segments):
            counts['turns'] += 1
            ball = part[-2] if len(part) > 1 else None
            if ball is None or ball['f'] != '0A16' or ball['from'] != '0AB9:7B58':
                differ(f'turn of slot {slot}: the ball is not drawn right before row 25')
                continue
            players = [c for c in part[:-2] if c['f'] == '6E28']
            own = [c for c in players if c['m']['player']['slot'] == slot]
            if own:
                counts['own_player_drawn'] += 1
                if players[-1] is not own[-1]:
                    differ(f'turn of slot {slot}: another player is drawn after him')
            counts['loose_ball_moves'] += sum(c['f'] == '0A16' and c['from'] == '0AB9:748B' for c in part[:-2])
        officials = [c['m']['record'] for c in segment if c['f'] == '087B']
        if [r for r in officials if r in LINESMEN_AND_REFEREE] != list(LINESMEN_AND_REFEREE):
            differ(f'the officials are drawn as {officials}, not linesmen then referee')
        steps = [k for k, c in enumerate(segment) if c['f'] == '00D6']
        counts['clock_steps'] += len(steps)
        if steps and any(c['f'] == '087B' for c in segment[steps[0]:]):
            differ('the clock is drawn before an official')
    return out, counts


def stored_cells_written_out(window):
    """Printed cells of a record that equal a cell of a view screen at the same place (a blank or nothing apart)."""
    out = []
    lists = [window['screen'], window['background']]
    for call in window['calls']:
        lists += [call.get('between', []), call.get('diff', []), call.get('background', [])]
    for cells in lists:
        for entry in cells:
            if len(entry) == 3 and entry[1] not in (0, 32) and (entry[1], entry[2]) in STORED.get(entry[0], ()):
                out.append(entry)
    return out


def points(windows):
    """What each window is kept for, and whether its calls hold it."""
    def calls(name):
        return windows[name]['calls'] if name in windows else []

    def has(name, test):
        return any(test(c) for c in calls(name))

    moved = {c['tick'] for c in calls('kick-off') if c['f'] == '6E28' and c['tick']
             and c['after']['ball_position'] != c['m']['ball']['position']}
    out = {
        'kick-off': has('kick-off', lambda c: c['f'] == 'DA41'),
        'two whole ticks, the ball moving': 'kick-off' in windows and turns(windows['kick-off'])[1]['whole_ticks'] >= 2
        and bool(moved),
        'a commentary line': has('commentary', lambda c: c['f'] == '0F94' and c['diff']),
    }
    out['a card'] = any(c['f'] == '09A3' and tuple(c['m']['shape']) in ((0xFE, 0x0E), (0xFE, 0x0C))
                        for w in windows.values() for c in w['calls'])
    for name, window in windows.items():
        for kind in window['kinds']:
            test = {'goal': lambda c: c['f'] == '02DF', 'yellow': lambda c: c['f'] == '09A3',
                    'red': lambda c: c['f'] == '09A3', 'added': lambda c: c['f'] == '00D6' and c['m']['value'] == 0}.get(kind)
            if test:
                out[kind] = has(name, test)
    return out


def problems(summary, windows):
    out = []
    week = recorded_week()
    for key in ('draws', 'image_sha256'):
        if summary.get(key) != week[key]:
            out.append(f'the week\'s {key} is {summary.get(key)}, the recorded week\'s {week[key]}')
    for run in summary['card_runs']:
        out += prefix_problems(run)
    for stored in summary['view_screens']:
        if stored != T643.stored_screen(stored['ds']):
            out.append(f'stored screen {stored["ds"]:04X} differs from the listing')
    model = REPLAY.Model(DATA, CELLS)
    found = []
    for name, window in windows.items():
        differences = replay(window, model)
        order, _ = turns(window)
        found += [dict(d, window=name) for d in differences] + [dict(d, window=name) for d in order]
        out += [f'{name}: a stored screen\'s cell is written out: {e}' for e in stored_cells_written_out(window)[:5]]
        flagged = {i for i, c in enumerate(window['calls']) if c.get('mismatch')}
        replayed = {d['call'] for d in differences if d['what'] in ('cells', 'memory')}
        if flagged != replayed:
            out.append(f'{name}: the capture flagged calls {sorted(flagged)}, the replay finds {sorted(replayed)}')
    out += [f'no record of: {what}' for what, held in points(windows).items() if not held]
    listed = json.loads(sorted(HERE.glob('differences-r*.json'))[-1].read_text())
    if listed != found:
        out.append(f'the differences found are not those listed: {found[:5]} ({len(found)}, listed {len(listed)})')
    return out


def found_differences(windows):
    out = []
    model = REPLAY.Model(DATA, CELLS)
    for name, window in windows.items():
        out += [dict(d, window=name) for d in replay(window, model)] + [dict(d, window=name) for d in turns(window)[0]]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', type=int, help='write differences-r000N.json (append-only)')
    args = ap.parse_args()
    summary, windows = latest()
    if args.record:
        with open(HERE / f'differences-r{args.record:04d}.json', 'x') as f:
            json.dump(found_differences(windows), f, separators=(',', ':'))
            f.write('\n')
        return 0
    wrong = problems(summary, windows)
    for line in wrong:
        print(line)
    calls = sum(len(w['calls']) for w in windows.values())
    cells = sum(len(c.get('diff', [])) for w in windows.values() for c in w['calls'])
    counts = {}
    for window in windows.values():
        for key, value in turns(window)[1].items():
            counts[key] = counts.get(key, 0) + value
    differences = len(found_differences(windows))
    print(f'T646: {len(windows)} windows, {calls} calls, {cells} cells changed, {counts}, differences {differences}: '
          + ('ok' if not wrong else 'FAIL'))
    return 0 if not wrong else 1


if __name__ == '__main__':
    sys.exit(main())
