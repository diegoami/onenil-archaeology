"""T297 (F292): the scout screen `01EF:0EA4` with `01EF:0E7D`, and the notice `1B55:6EDF`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import signal
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t297_check", ROOT / "runs/T297/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


class MutantTimeout(BaseException):         # not an Exception: the checker's own `except Exception` must not swallow it
    pass


def _timeout(signum, frame):
    raise MutantTimeout('a mutant ran too long')


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng, name) for name in check.NAMES for _ in range(40)] + [n[1:4] for n in check.NAMED] + check.boundary_cases()


SMALL = small_cases()


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    mod.__file__ = str(check.HERE / 'model.py')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


# ---------------------------------------------------------------- the listing and the tables

def test_the_listing_holds_every_pinned_routine_and_cited_instruction():
    assert check.listing_problems() == []


@pytest.mark.parametrize('key', sorted(check.PINS))
def test_a_changed_routine_is_found(key):
    name = check.PINS[key][0]
    lines = check.read_listing(name).splitlines()
    head = next(i for i, l in enumerate(lines) if l.startswith(f'; ---- routine {key[0]}:{key[1]}'))
    body = next(i for i in range(head + 1, len(lines)) if lines[i][:4].isalnum() and lines[i][4:6] == '  ')
    lines[body] = lines[body][:6] + ('00' if lines[body][6:8] != '00' else '01') + lines[body][8:]
    problems = check.listing_problems(read=lambda n: '\n'.join(lines) if n == name else check.read_listing(n))
    assert f'{key[0]}:{key[1]} in {name} changed' in problems


def test_a_missing_routine_is_found():
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_01EF_02.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_01EF_02.asm']


@pytest.mark.parametrize('site', check.CITED[::7] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


def test_the_named_claims_set_the_state_they_name():
    """Each named call writes whole data-segment addresses (the lesson of T280)."""
    for claim, routine, args, spec in check.NAMED:
        for key in spec['ds']:
            assert 0 <= key < 0x10000, claim
    assert check.build_state(check.call('0E7D', (), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('TEAMS, TABLE, P8 = 0xD7C2, 0xD7D2, 0xD7BA', 'TEAMS, TABLE, P8 = 0xD7D2, 0xD7C2, 0xD7BA'),
    ('TEAMS, TABLE, P8 = 0xD7C2, 0xD7D2, 0xD7BA', 'TEAMS, TABLE, P8 = 0xD7C2, 0xD7D2, 0xD7BE'),
    ('LIST, COUNT = 0xD1DA, 0xD686', 'LIST, COUNT = 0xD1DB, 0xD686'),
    ('LIST, COUNT = 0xD1DA, 0xD686', 'LIST, COUNT = 0xD1DA, 0xD688'),
    ('MANAGER_CLUB = 0xDCB9', 'MANAGER_CLUB = 0xDCBA'),
    ('KEY = 0xDE88', 'KEY = 0xDE89'),
    ('BUFFER = 0xDD5C', 'BUFFER = 0xDD58'),
    ('SCREEN = 0xFA0', 'SCREEN = 0xFA1'),
    ("src = ds if seg == DS_SEG else reg['text']", "src = reg['text']"),
    ('count = min(src[off & 0xFFFF], 0x50)', 'count = min(src[off & 0xFFFF], 0x4F)'),
    ('count = min(src[off & 0xFFFF], 0x50)', 'count = src[off & 0xFFFF]'),
    ('src[(off + 1 + i) & 0xFFFF]', 'src[(off + i) & 0xFFFF]'),
    ("calls.append(('052F', ('ds', BUFFER), ('ds', 0x2B70)))", "calls.append(('052F', ('ds', BUFFER), ('ds', 0x2B71)))"),
    ("calls.append(('0EE3', ds[(MANAGER_CLUB + fw(8)) & 0xFFFF], 1, 1))", "calls.append(('0EE3', ds[(MANAGER_CLUB + fw(6)) & 0xFFFF], 1, 1))"),
    ("calls.append(('0EE3', ds[(MANAGER_CLUB + fw(8)) & 0xFFFF], 1, 1))", "calls.append(('0EE3', ds[(MANAGER_CLUB + fw(8)) & 0xFFFF], 1, 2))"),
    ("calls.append(('052F', ('ds', BUFFER), ('ds', 0x4EDA)))", "calls.append(('052F', ('ds', BUFFER), ('ds', 0x4EDB)))"),
    ("calls.append(('041B', 0xF, ('str', tuple(text)), 0x17, 1, ('ds', BUFFER)))", "calls.append(('041B', 0xE, ('str', tuple(text)), 0x17, 1, ('ds', BUFFER)))"),
    ("calls.append(('041B', 0xF, ('str', tuple(text)), 0x17, 1, ('ds', BUFFER)))", "calls.append(('041B', 0xF, ('str', tuple(text)), 0x16, 1, ('ds', BUFFER)))"),
    ("calls.append(('099B',))\n    elif name == '0E7D':", "pass\n    elif name == '0E7D':"),
    ("local = {'kind': frame[FRAME - 6]}", "local = {'kind': frame[FRAME - 5]}"),
    ('frame[FRAME - 2], frame[FRAME - 1], frame[FRAME - 5] = 1, 0, 1', 'frame[FRAME - 2], frame[FRAME - 1], frame[FRAME - 5] = 1, 0, 0'),
    ('frame[FRAME - 2], frame[FRAME - 1], frame[FRAME - 5] = 1, 0, 1', 'frame[FRAME - 2], frame[FRAME - 1], frame[FRAME - 5] = 2, 0, 1'),
    ("        calls.append(('0085',))\n        calls.append(('0572', local['kind']))", "        calls.append(('0572', local['kind']))"),
    ("        calls.append(('0572', local['kind']))", "        calls.append(('0572', local['kind'] ^ 1))"),
    ('        if manager_club() != 0:', '        if manager_club() == 0:'),
    ("level = reg['teams'][(u16(ds, TEAMS) + (manager_club() * 0x3E & 0xFFFF) - 7) & 0xFFFF]", "level = reg['teams'][(u16(ds, TEAMS) + (manager_club() * 0x3E & 0xFFFF) - 6) & 0xFFFF]"),
    ("'kind': int(1 <= level <= 4)", "'kind': int(1 <= level <= 5)"),
    ("'kind': int(1 <= level <= 4)", "'kind': int(0 <= level <= 4)"),
    ("'kind': int(1 <= level <= 4)", "'kind': int(1 < level <= 4)"),
    ("w4 = local['b5'] + local['w2'] - 1 & 0xFFFF", "w4 = local['b5'] + local['w2'] & 0xFFFF"),
    ("calls.append(('0DB2', local['w2'], local['b5'], local['kind'], ('ss',)))", "calls.append(('0DB2', local['b5'], local['w2'], local['kind'], ('ss',)))"),
    ('ds[KEY] = key & 0xFF', 'ds[KEY] = key & 0x7F'),
    ('if ds[KEY] == 2:', 'if ds[KEY] == 3:'),
    ('if u16(ds, COUNT) > 0:', 'if u16(ds, COUNT) > 1:'),
    ('pid = u16(ds, LIST + 2 * w4)', "pid = u16(ds, LIST + 2 * local['w2'])"),
    ("calls.append(('0D49', pid))", "calls.append(('0D49', pid + 1))"),
    ('(pid << 3 & 0xFFFF)) & 0xFFFF] == manager_club():', '(pid << 3 & 0xFFFF)) & 0xFFFF] != manager_club():'),
    ('elif ds[KEY] in (7, 8):', 'elif ds[KEY] in (7, 9):'),
    ('elif ds[KEY] in (7, 8):', 'elif ds[KEY] in (6, 8):'),
    ("local['kind'] ^= 1", "local['kind'] = 1"),
    ("calls.append(('0FD7', u16(ds, COUNT), 0x14, ('ss',), ('ss',)))", "calls.append(('0FD7', u16(ds, COUNT), 0x15, ('ss',), ('ss',)))"),
    ("local['b5'], local['w2'] = queue['0FD7'].pop(0)", "local['w2'], local['b5'] = queue['0FD7'].pop(0)"),
    ("local['b5'] &= 0xFF", "local['b5'] &= 0x7F"),
    ("local['w2'] &= 0xFFFF", "local['w2'] &= 0xFF"),
    ('                if done & 0xFF:', '                if done & 0x7F:'),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    signal.signal(signal.SIGALRM, _timeout)
    signal.alarm(120)                       # a wrong reading of the quicksort's scans may never end: that too is a rule found wrong
    try:
        found = check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []
    except MutantTimeout:
        found = True
    finally:
        signal.alarm(0)
    assert found


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    record = json.loads(json.dumps(RECORD))
    record['cases'][0]['balanced'] = not record['cases'][0]['balanced']
    assert check.record_problems(record) != []
    assert check.record_problems({**RECORD, 'cases': RECORD['cases'][:-1]}) == ['the record and the cases differ in number']


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
