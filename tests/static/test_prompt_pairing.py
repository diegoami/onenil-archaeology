"""T392 (F387): the yes/no prompt `06E8:3082` and the club pairing `1B55:3D6D`: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t392_check", ROOT / "runs/T392/check.py")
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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0006_01.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0006_01.asm']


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
    assert check.build_state(check.call('3D6D', (0,), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('KEY = 0xDE88', 'KEY = 0xDE89'),
    ('KEYS = 0xA2CA', 'KEYS = 0xA2CB'),
    ('YES = 0x59', 'YES = 0x4E'),
    ('DEFAULT_KEY = 0x59', 'DEFAULT_KEY = 0x4E'),
    ('TABLE = 0xD7D6', 'TABLE = 0xD7D7'),
    ('TABLE_SIZE = 0xB0', 'TABLE_SIZE = 0xAF'),
    ('SORTED = 0xD7D5', 'SORTED = 0xD7D4'),
    ('CLUB_SIZE = 0x3E', 'CLUB_SIZE = 0x3D'),
    ('POSITION = 0x33', 'POSITION = 0x34'),
    ('STRENGTH = 0x37', 'STRENGTH = 0x36'),
    ('LIMIT = 5', 'LIMIT = 6'),
    ('LIMIT = 5', 'LIMIT = 4'),
    ('CLUBS = 0x40', 'CLUBS = 0x41'),
    ('CAL = 0x180', 'CAL = 0x181'),
    ('CAL_SIZE = 0xAE', 'CAL_SIZE = 0xAD'),
    ('CAL_BACK = 0xB0', 'CAL_BACK = 0xAE'),
    ('PAIRS = 0x1153', 'PAIRS = 0x1154'),
    ('SLOTS = 0x1263', 'SLOTS = 0x1264'),
    ('ROUNDS = 0x10', 'ROUNDS = 0x0F'),
    ('ROUNDS = 0x10', 'ROUNDS = 0x11'),
    ('            if ds[KEYS + (key >> 3)] & (1 << (key & 7)):', '            if ds[KEYS + (key >> 3)] & (1 << (key & 3)):'),
    ('            if ds[KEYS + (key >> 3)] & (1 << (key & 7)):', '            if ds[KEYS + (key >> 4)] & (1 << (key & 7)):'),
    ('        value = int(key == YES)', '        value = int(key != YES)'),
    ("            helper('2FB1', *ptr_a, *ptr_b, number)", "            helper('2FB1', *ptr_b, *ptr_a, number)"),
    ('        original = bytes(ds[TABLE:TABLE + TABLE_SIZE])', '        original = bytes(ds[TABLE:TABLE + TABLE_SIZE - 1])'),
    ('            ds[SORTED + record(club, POSITION)] = club', '            ds[SORTED + record(club, POSITION) + 1] = club'),
    ("        draw = helper('076D', 0x1E)", "        draw = helper('076D', 0x1F)"),
    ("        helper('3C82')\n", "        helper('3C82')\n        helper('3C82')\n"),
    ('                if ds[PAIRS + 16 * i + j] != draw:', '                if ds[PAIRS + 16 * j + i] != draw:'),
    ('                if ds[PAIRS + 16 * i + j] != draw:', '                if ds[PAIRS + 16 * i + j] != draw & 0xFF:'),
    ('                if ds[PAIRS + 16 * i + j] != draw:', '                if ds[PAIRS + 16 * i + j] == draw:'),
    ('                for t in range(1, 12):', '                for t in range(1, 11):'),
    ('                for t in range(1, 12):', '                for t in range(0, 12):'),
    ('                    a = ds[SORTED + ds[SLOTS + t] + i]', '                    a = ds[SORTED + ds[SLOTS + t] + j]'),
    ('                    c = ds[SORTED + ds[SLOTS + t] + j]', '                    c = ds[SORTED + ds[SLOTS + t] + i]'),
    ('                    if strong(record(a, STRENGTH)) and strong(record(c, STRENGTH)):', '                    if strong(record(a, STRENGTH)) or strong(record(c, STRENGTH)):'),
    ('                    if strong(record(a, STRENGTH)) and strong(record(c, STRENGTH)):', '                    if strong(record(a, STRENGTH)) and not strong(record(c, STRENGTH)):'),
    ('                    if calendar(a) or calendar(c):', '                    if calendar(a) and calendar(c):'),
    ('                    if calendar(a) or calendar(c):', '                    if calendar(a):'),
    ("                    ax = helper('0E7A', a)\n                    go = False\n                    if not ax & 0xFF:", "                    ax = helper('0E7A', a)\n                    go = False\n                    if not ax:"),
    ('                        go = not ax & 0xFF\n', '                        go = not ax\n'),
    ("                        ax = helper('3CE5', a, c, week)", "                        ax = helper('3CE5', c, a, week)"),
    ('                        go = bool(ax & 0xFF)', '                        go = bool(ax)'),
    ('                        high = ax & 0xFF00\n', '                        high = 0\n'),
    ("helper('3B99', a | high, c | high, week & 0xFF | high, 2, 0)", "helper('3B99', a | high, c | high, week | high, 2, 0)"),
    ("helper('3B99', a | high, c | high, week & 0xFF | high, 2, 0)", "helper('3B99', a | high, c | high, week & 0xFF | high, 2, 1)"),
    ('        ds[TABLE:TABLE + TABLE_SIZE] = original', '        pass'),
    ('            return cal[(CAL + CAL_SIZE * club + 3 * week - CAL_BACK) & 0xFFFF]', '            return cal[(CAL + CAL_SIZE * club + 2 * week - CAL_BACK) & 0xFFFF]'),
    ('            key = bytes([key]).upper()[0]', '            key = key'),
    ('    return LIMIT <= value < 0x80', '    return LIMIT <= value'),
    ('    return LIMIT <= value < 0x80', '    return LIMIT < value < 0x80'),
    ('    return LIMIT <= value < 0x80', '    return LIMIT <= value <= 0x80'),
    ('    return LIMIT <= value < 0x80', '    return LIMIT <= value < 0x7F'),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    signal.signal(signal.SIGALRM, _timeout)
    signal.alarm(40)                        # a wrong reading may loop for ever: that too is a rule found wrong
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
