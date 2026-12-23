#!/usr/bin/env python3
"""T490: `24BC:141F` (the current directory) and `26C9:092C` run as machine code against plain models (F485)."""
import argparse
import hashlib
import importlib.util
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't490_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'directory-r0001.json'
ROUTINES = ['24BC:141F', '26C9:092C', '26C9:0B53', '26C9:0B6D', '26C9:0BD2']
FUZZ, SEED = 600, 1
ALPHABET = b'ABCxyz019 _-.\\'


# ---- the listing -----------------------------------------------------------------------------------------------------------------------------------------------------

def routine_lines(routine):
    seg = routine.split(':')[0]
    for path in sorted(CODE.glob(f'seg_{seg}_*.asm')):
        lines = path.read_text().splitlines()
        heads = [i for i, line in enumerate(lines) if line.startswith('; ---- routine')]
        for k, i in enumerate(heads):
            if re.match(rf'; ---- routine {routine}\b', lines[i]):
                end = heads[k + 1] if k + 1 < len(heads) else len(lines)
                body = []
                for line in lines[i + 1:end]:
                    if line.startswith('; data'):
                        break
                    if line.strip():
                        body.append(line)
                return path.name, body
    return None, None


def pins_now():
    out = {}
    for r in ROUTINES:
        name, body = routine_lines(r)
        out[r] = [len(body), hashlib.sha256('\n'.join(body).encode()).hexdigest()]
    return out


# ---- the cases -------------------------------------------------------------------------------------------------------------------------------------------------------

def cases_of(count=FUZZ, seed=SEED):
    """(routine, path, current drive, drive, maxlen, fill): every path length 0 .. 72 with both kinds of last character and a failed
    AH=47h for every current drive, then random ones."""
    out = []
    for n in range(73):
        for tail in (b'A', b'\\'):
            out.append(('141F', (b'D' * n)[:-1] + tail if n else b'', 2, 0, 0x44, 0x5C if n % 2 else 0))
    for current in range(26):
        out.append(('141F', None, current, 0, 0x44, 0))
    for drive in (0, 1, 3, 26, 0xBF, 0xC0, 0x100, 0x103):
        for maxlen in (0, 1, 2, 3, 4, 10, 0x44, 0xFF):
            out.append(('092C', b'GAMES\\ONE', 2, drive, maxlen, 0x41))
    out.append(('092C', None, 0xFF, 0, 0x44, 0))
    rng = random.Random(seed)
    for _ in range(count):
        path = None if rng.random() < 0.1 else bytes(rng.choice(ALPHABET) for _ in range(rng.choice([0, 1, rng.randrange(20), rng.randrange(60, 80)])))
        if path is not None and rng.random() < 0.3:
            path += b'\\'
        routine = rng.choice(['141F', '141F', '092C'])
        drive, maxlen = (0, 0x44) if routine == '141F' else (rng.choice([0, rng.randrange(27)]), rng.choice([0, 0x44, rng.randrange(80)]))
        out.append((routine, path, rng.randrange(26), drive, maxlen, rng.choice([0, 0x5C, rng.randrange(256)])))
    return out


def expected(model, case):
    routine, path, current, drive, maxlen, _ = case
    if routine == '141F':
        return model.current_directory(path, current)
    return model.drive_directory(path, current, drive, maxlen)


def compare(out, case, model=MODEL):
    calls, text = expected(model, case)
    fill, routine = case[5], case[0]
    bad = []
    if not out['returned']:
        return ['did not return']
    if out['calls'] != calls:
        bad.append(f"DOS calls {out['calls']} != {calls}")
    if out['string'] != text[:0xFF] or len(text) > 0xFF:
        bad.append(f"string {out['string']} != {text}")
    if out['past'] != bytes([fill]) * len(out['past']):
        bad.append('a byte after the string was written')
    if out['popped'] != (4 if routine == '141F' else 12):
        bad.append(f"popped {out['popped']}")
    if (out['ds'], out['bp']) != (ORACLE.DS_SEG, 0x1234):
        bad.append(f"DS {out['ds']:04X} BP {out['bp']:04X}")
    return bad


_OUT = {}
_MACHINE = []


def machine_of():
    """one emulator for the whole process: each holds about 1 GiB of address space"""
    if not _MACHINE:
        _MACHINE.append(ORACLE.Machine())
    return _MACHINE[0]


def run_case(machine, case):
    if case not in _OUT:
        routine, path, current, drive, maxlen, fill = case
        _OUT[case] = machine.run(routine, path, current, drive, maxlen, fill)
    return _OUT[case]


def all_problems(model=MODEL, cases=None, first=False):
    machine = machine_of()
    bad = []
    for i, case in enumerate(cases if cases is not None else cases_of()):
        bad += [f'case {i} {case[0]} {case[1]!r}: {p}' for p in compare(run_case(machine, case), case, model)]
        if bad and first:
            break
    return bad


def probe_problems(model=MODEL, cases=None):
    return all_problems(model, cases, first=True)


# ---- the claims ------------------------------------------------------------------------------------------------------------------------------------------------------

def call_sites():
    """the listing's far calls of 26C9:092C and the calls of 24BC:141F (only 24BC can call it near)."""
    far, near = [], []
    for path in sorted(CODE.glob('seg_*.asm')):
        seg = path.name.split('_')[1]
        for line in path.read_text().splitlines():
            if re.search(r'\bcall far 26C9:092C\b', line):
                far.append(f'{seg}:{line[:4]}')
            if re.search(r'\bcall far 24BC:141F\b', line) or (seg == '24BC' and re.search(r'\bcall 0x141f$', line)):
                near.append(f'{seg}:{line[:4]}')
    return {'092C': far, '141F': near}


def claim_problems(model=MODEL):
    bad = []
    machine = machine_of()

    def need(ok, text):
        if not ok:
            bad.append(text)

    def run(routine, path, current, drive=0, maxlen=0x44, fill=0):
        out = machine.run(routine, path, current, drive, maxlen, fill)
        bad.extend(compare(out, (routine, path, current, drive, maxlen, fill), model))
        return out

    need(run('141F', b'ONENIL', 2)['string'] == b'C:\\ONENIL\\', 'the backslash is appended')
    need(run('141F', b'', 2)['string'] == b'C:\\', 'the root gets no second backslash')
    need(run('141F', None, 3)['string'] == b'D:\\', 'a failed AH=47h gives the root')
    need(run('141F', b'X' * 64, 2)['string'] == b'C:\\' + b'X' * 64 + b'\\', 'the longest DOS path (64) fits with its backslash')
    need(run('141F', b'X' * 65, 2)['string'] == b'C:\\' + b'X' * 65, 'from 68 characters the backslash is cut off')
    need(run('092C', b'A', 2, drive=1)['calls'] == [('47', 1)], 'a given drive asks DOS for no current drive')
    need(run('092C', b'ABCDEF', 2, maxlen=5)['string'] == b'C:\\AB', 'maxlen cuts the string')
    need(run('092C', b'ABCDEF', 2, maxlen=0)['string'] == b'C:\\ABCDEF', 'maxlen 0 is no limit')
    return bad


def record_now():
    machine = machine_of()
    rows = []
    for case in cases_of():
        out = run_case(machine, case)
        rows.append([case[0], None if case[1] is None else case[1].hex(), *case[2:], out['string'].hex(), [list(c) for c in out['calls']], out['popped']])
    digest = hashlib.sha256(json.dumps(rows).encode()).hexdigest()
    return {'pins': pins_now(), 'calls': call_sites(), 'cases': len(rows), 'digest': digest, 'sample': rows[:4] + rows[-2:]}


def listing_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    now = record_now()
    return [f'{key} differs from the record' for key in now if now[key] != record.get(key)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    if args.record:
        if RECORD.exists():
            sys.exit(f'{RECORD.name} exists: records are never overwritten')
        RECORD.write_text(json.dumps(record_now(), indent=1) + '\n')
    bad = all_problems() + claim_problems() + listing_problems()
    for p in bad[:20]:
        print(p)
    print(f'{len(cases_of())} cases, {len(bad)} problems')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
