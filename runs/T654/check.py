#!/usr/bin/env python3
"""T654 (F649): draw the staff message of `01EF:36E5` again from the listings, and compare the rule (`model.py`) with the machine code.

    python3 runs/T654/check.py --check            the three parts side by side
    python3 runs/T654/check.py --part NAME        one of records, leak, model
    python3 runs/T654/check.py --record N         write message-r000N.json (append-only)

The capture lock is not needed (the listing's code runs in Unicorn, no emulator of the original). `.cache` is not read.
"""
import argparse
import functools
import hashlib
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't654_{name}', HERE / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ORACLE, STATES, MODEL = _load('oracle'), _load('states'), _load('model')
ASSISTANT = STATES.ASSISTANT_KIND
ONE, TWO = STATES.HUMANS
A = STATES.COMPUTER
FILL = bytes([ord('#'), 7]) * (ORACLE.SIZE // 2)      # what a screen holds before the message, in the comparisons
SEED = 24                                             # a draw state at which one pass of `37A6` tells both managers
LONG = {ONE: b'ABCDEFGHIJKLMNO', A: b'PQRSTUVWXYZABCD'}
SHORT = {ONE: b'A', A: b'B'}


@functools.lru_cache(maxsize=None)
def machine_of():
    return ORACLE.Machine()


# the recorded states: name -> (what is run, its changes, keys)
NAMED = {
    'manager 1 told': ('event', {'b': ONE}, [13]),
    'manager 2 told': ('event', {'b': TWO}, [13]),
    'F5 answers it: no print question': ('event', {'b': ONE}, [205]),
    'Esc answers it': ('event', {'b': ONE}, [1]),
    'no key yet: it waits': ('event', {'b': ONE}, []),
    'the longest names': ('event', {'b': ONE, 'names': LONG}, [13]),
    'the shortest names': ('event', {'b': ONE, 'names': SHORT}, [13]),
    'a computer club B: nothing is shown': ('event', {'b': 11}, [13]),
    'over the manager of the month box': ('after award', {'b': ONE}, [13]),
    'one pass of 37A6 tells both managers': ('pass', {}, [13, 13]),
}


def run_named(name, patches=()):
    """The calls of one named state: (the result of the last call, the screen origins left by earlier calls or None)."""
    what, changes, keys = NAMED[name]
    m = machine_of()
    changes = dict(changes)
    if what == 'event':
        b = changes.pop('b')
        return m.call(keys=keys, patches=patches, **STATES.event(ORACLE, A, b, ASSISTANT, **changes)), None
    if what == 'pass':
        ds, regions = STATES.world(ORACLE, rival=True, seed=SEED)
        return m.call('01EF:37A6', [], ds, regions, keys, near=True, patches=patches), None
    b = changes.pop('b')
    ds, regions = STATES.world(ORACLE, leagues=True)
    award = m.call('1B55:7164', [], ds, regions, [13], patches=patches)
    assert award['returned']
    club_a = STATES.event(ORACLE, A, b, ASSISTANT)
    result = m.call(club_a['routine'], club_a['words'], award['ds'], award['regions'], keys, near=True, frame=club_a['frame'],
                    patches=patches)
    return result, award['origin']


def staff_words(clubs, club):
    record = 62 * (club - 1)
    return [int.from_bytes(clubs[record + 0x28 + 2 * k:record + 0x2A + 2 * k], 'little') for k in (0, 1)]


def stored_screen(at):
    """The stored screen at DS:`at` by digests only: of its bytes in the data segment and of the cells it decodes to."""
    ds = ORACLE.LISTING.data_bytes(0, 0x10000)
    length, _, cells = ORACLE.walk_block(ds, at)
    body = b''.join(c.to_bytes(2, 'little') + bytes([code, attribute]) for c, code, attribute in cells)
    return {'ds': at, 'length': length, 'bytes_sha256': hashlib.sha256(bytes(ds[at:at + length])).hexdigest(),
            'cells': len(cells), 'cells_sha256': hashlib.sha256(body).hexdigest()}


def draw(names=None, patches=()):
    """The record: one entry for each key read (one entry with no capture for a state that reads none)."""
    out, used = [], set()
    for name, (what, changes, keys) in NAMED.items():
        if names and name not in names:
            continue
        result, before = run_named(name, patches)
        inputs = {'run': what, **{k: v for k, v in changes.items() if k != 'names'}, 'keys': keys}
        if 'names' in changes:
            inputs['names'] = {str(c): n.decode() for c, n in changes['names'].items()}
        for at, shot in enumerate(result['shots']):
            origin = shot['origin'] if before is None else [new if new is not None else old for new, old in zip(shot['origin'], before)]
            entry = {'name': name, 'capture': at, 'inputs': inputs, 'key': shot['key'],
                     'staff_at_read': {str(c): staff_words(shot['clubs'], c) for c in (ONE, TWO)}}
            entry.update(ORACLE.split(shot['screen'], origin))
            used.update(entry['screens'].values())
            out.append(entry)
        ends = {'returned': result['returned'], 'keys_used': result['used'],
                'staff_after': {str(c): staff_words(result['regions']['clubs'], c) for c in (ONE, TWO)}}
        if result['shots']:
            out[-1]['ends'] = ends
        else:
            out.append({'name': name, 'capture': None, 'inputs': inputs, 'ends': ends})
    return {'task': 'T654', 'edition': '96', 'box': 'message', 'stored_screens': [stored_screen(at) for at in sorted(used)],
            'states': out}


def text(record):
    """The record as compact JSON, one capture a line."""
    head = {k: v for k, v in record.items() if k != 'states'}
    lines = ',\n'.join(json.dumps(s, separators=(',', ':')) for s in record['states'])
    return json.dumps(head)[:-1] + ', "states": [\n' + lines + '\n]}\n'


def latest():
    return json.loads(sorted(HERE.glob('message-r*.json'))[-1].read_text())


def captures(record, name):
    return [s for s in record['states'] if s['name'] == name]


def printed_text(capture, row):
    """The printed characters of one row of a capture, a blank where nothing was printed."""
    line = [' '] * 80
    for r, column, code, _ in capture['cells']:
        if r == row and code is not None:
            line[column - 1] = bytes([code or 32]).decode('cp437')
    return ''.join(line)


def differences(record, fresh):
    """What in `record` the fresh drawing does not give."""
    out = []
    if record['stored_screens'] != fresh['stored_screens']:
        out.append('the stored screens differ')
    a = {(s['name'], s['capture']): s for s in record['states']}
    b = {(s['name'], s['capture']): s for s in fresh['states']}
    for key in sorted(set(a) | set(b), key=str):
        if key not in a or key not in b:
            out.append(f'{key}: only on one side')
            continue
        for field in sorted(set(a[key]) | set(b[key])):
            if a[key].get(field) != b[key].get(field):
                out.append(f'{key}: {field} differs')
    return out


def altered_stored_screens(record):
    """Patches that change every character byte of the record's stored screens (to another printable character)."""
    ds = ORACLE.LISTING.data_bytes(0, 0x10000)
    patches = []
    for screen in record['stored_screens']:
        for at in ORACLE.walk_block(ds, screen['ds'])[1]:
            patches.append((ORACLE.DS_SEG * 16 + at, bytes([0x7E if ds[at] != 0x7E else 0x7D])))
    return patches


def leaks():
    """The recorded cells that change when the stored screens' characters are changed: they came from a stored screen
    after all. None is allowed (rule 14)."""
    record = latest()
    fresh = json.loads(json.dumps(draw(patches=altered_stored_screens(record))))
    after = {(s['name'], s['capture']): {(c[0], c[1]): c[2] for c in s.get('cells', [])} for s in fresh['states']}
    out = []
    for state in record['states']:
        key = (state['name'], state['capture'])
        for row, column, code, _ in state.get('cells', []):
            if code is not None and after.get(key, {}).get((row, column)) != code:
                out.append((key, row, column))
    return out


def machine(b, keys, kind=ASSISTANT, names=None):
    """One call of `36E5` for the club B over a filled screen: what is shown, what it takes, what it leaves."""
    call = STATES.event(ORACLE, A, b, kind, names=names)
    call['regions'] = {**call['regions'], 'screen': FILL}
    result = machine_of().call(keys=list(keys), **call)
    shots = result['shots']
    screen = [(s['screen'][3840::2].decode('cp437'), sorted(set(s['screen'][3841::2])), s['screen'][:3840] == FILL[:3840]) for s in shots]
    return {'seen': (len(shots), result['used'], result['returned']), 'screen': screen,
            'row_given_back': result['returned'] and result['screen'] == FILL[:4000],
            'unmoved_at_read': all(s['clubs'] == call['regions']['clubs'] and s['staff'] == call['regions']['staff'] for s in shots),
            'b_word': staff_words(result['regions']['clubs'], b)[kind]}


def cases_of():
    """(club B, keys, kind, names): every key code and other words at both managers, every pair of name lengths, the computer
    clubs, the kind 0 (which `37A6` never passes with a human B) and random sequences."""
    out = [(b, (k,), ASSISTANT, None) for b in STATES.HUMANS for k in range(256)]
    out += [(ONE, (k,), ASSISTANT, None) for k in (256, 0x0D00, 0x1C0D, 0x3B00, 0x3F00, 0x7FFF, 0x8000, 0xFFFF)]
    letters = b'ABCDEFGHIJKLMNO'
    out += [(ONE, (13,), ASSISTANT, {ONE: letters[:m], A: letters[::-1][:n]}) for m in range(1, 16) for n in range(1, 16)]
    out += [(b, keys, kind, None) for b in (ONE, TWO, 1, 2, 4, 6, 11, 100, 176) for keys in ((), (13,), (13, 13)) for kind in (0, 1)]
    rng = random.Random(654)
    out += [(rng.randrange(1, 177), tuple(rng.randrange(256) for _ in range(rng.randrange(4))), rng.randrange(2), None) for _ in range(100)]
    return [c for c in out if c[0] != A]


def comparison_problems(model=MODEL, cases=None):
    """Where the model and the machine code differ (the first five)."""
    out = []
    for b, keys, kind, names in cases if cases is not None else cases_of():
        got = machine(b, keys, kind, names)
        reads, used, returned = model.run(b, STATES.HUMANS, keys)
        said = model.told(b, STATES.HUMANS)
        line = model.row25(*(STATES.club_name(c, names or {}).decode() for c in (b, A)))
        want = [(line, [model.ATTRIBUTE], True)] * reads if said else []
        bad = []
        if got['seen'] != (reads, used, returned):
            bad.append(f'(reads, keys, returned) {got["seen"]}, the model {(reads, used, returned)}')
        if got['screen'] != want:
            bad.append(f'the screen {got["screen"]}, the model {want}')
        if not got['unmoved_at_read']:
            bad.append('the staff tables changed before the key')
        if returned and not got['row_given_back']:
            bad.append('the screen is not given back')
        if returned and (got['b_word'] == 0) != said:            # a human B is left without one; a computer B hires
            bad.append(f'B\'s staff word {got["b_word"]}')
        if bad:
            out.append(f'B {b} {keys} kind {kind} {names}: ' + '; '.join(bad))
            if len(out) == 5:
                break
    return out


def records_problems():
    return differences(latest(), json.loads(json.dumps(draw())))


def leak_problems():
    return [f'a stored screen\'s cell is written out: {x}' for x in leaks()[:5]]


PARTS = {'records': records_problems, 'leak': leak_problems, 'model': comparison_problems}


def check():
    """The parts side by side, one process each; a part passes only if it exits 0 and printed its own done line."""
    jobs = {name: subprocess.Popen([sys.executable, '-B', str(HERE / 'check.py'), '--part', name], stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True) for name in PARTS}
    failed = False
    for name, job in jobs.items():
        out = job.communicate()[0]
        print(out, end='')
        failed |= job.returncode != 0 or f'T654 part {name}: done, ok' not in out.splitlines()
    print('T654 check:', 'FAILED' if failed else 'ok')
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--part', choices=sorted(PARTS))
    parser.add_argument('--record', type=int)
    args = parser.parse_args()
    if args.record:
        with open(HERE / f'message-r{args.record:04d}.json', 'x') as out:
            out.write(text(draw()))
        return 0
    if args.part:
        found = PARTS[args.part]()
        for line in found:
            print(line)
        print(f'T654 part {args.part}: done, {"FAILED" if found else "ok"}')
        return 1 if found else 0
    return check()


if __name__ == '__main__':
    raise SystemExit(main())
