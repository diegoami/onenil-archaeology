"""T485 (F480): four routines of the helper unit `232A` (011D, 07F6, 0869, 0F16): the listing, the tables, the rule against the
routines' machine code, the record."""
import importlib.util
import json
import random
import resource
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t485_check", ROOT / "runs/T485/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    cases = []
    for seed, count in check.FUZZ:
        rng = random.Random(seed)
        cases += [check.random_case(rng) for _ in range(count)]
    return cases + [named[1:] for named in check.NAMED] + check.boundary_cases()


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
    assert problems == [f'{key[0]}:{key[1]} in {name} changed']


def test_a_missing_routine_is_found():
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_03.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_03.asm']


@pytest.mark.parametrize('site', check.CITED, ids=lambda s: f'{s[0]}:{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('SS_SEG = 0x9000', 'SS_SEG = 0x9001'),
    ('LIMIT = 0x50 ', 'LIMIT = 0x4F '),
    ('LIMIT = 0x50 ', 'LIMIT = 0x51 '),
    ('LOCAL = 0xFF94', 'LOCAL = 0xFF95'),
    ('CELL = 0xFF5B', 'CELL = 0xFF5C'),
    ('PRINTER = 0xC8 ', 'PRINTER = 0xC9 '),
    ('LINE, PAGE = 0xA32E, 0xA330', 'LINE, PAGE = 0xA32F, 0xA330'),
    ('LINE, PAGE = 0xA32E, 0xA330', 'LINE, PAGE = 0xA32E, 0xA331'),
    ('ASK, FAIL = 0x0824, 0x0849', 'ASK, FAIL = 0x0825, 0x0849'),
    ('UNIT, DATA = 0x232A, 0x2864', 'UNIT, DATA = 0x232B, 0x2864'),
    ('UNIT, DATA = 0x232A, 0x2864', 'UNIT, DATA = 0x232A, 0x2865'),
    ('range(0x21, 0x81)', 'range(0x21, 0x80)'),
    ('range(0x21, 0x81)', 'range(0x22, 0x81)'),
    ('range(0x21, 0x81)', 'range(0x21, 0x82)'),
    ("(1 << (((n - 1) & 0xFFFF) & 0xFF & 31)) & 0xFFFF", "(1 << ((n - 1) & 7)) & 0xFFFF"),
    ("(1 << (((n - 1) & 0xFFFF) & 0xFF & 31)) & 0xFFFF", "(1 << (n & 31)) & 0xFFFF"),
    ("(1 << (((n - 1) & 0xFFFF) & 0xFF & 31)) & 0xFFFF", "(1 << (((n - 1) & 0xFFFF) & 0xFF)) & 0xFFFF"),
    ('if flag & 0xFF else', 'if flag else'),
    ('(memory[offset] | (bit & 0xFF)) if', '(memory[offset] ^ (bit & 0xFF)) if'),
    ('(memory[offset] & ~bit & 0xFF)', '(memory[offset] & bit & 0xFF)'),
    ("calls.append(('06BE', LOCAL, SS_SEG, string(offset)))", "calls.append(('06BE', SS_SEG, LOCAL, string(offset)))"),
    ("n = min(memory[at], LIMIT)", "n = memory[at]"),
    ('key in (5, 7) and not negative and value > 1', 'key in (5, 7) and not negative and value > 0'),
    ('key in (5, 7) and not negative and value > 1', 'key in (5, 6) and not negative and value > 1'),
    ('key in (5, 7) and not negative and value > 1', 'key in (5, 7) and value > 1'),
    ('(negative or value < maximum)', '(negative or value <= maximum)'),
    ('(negative or value < maximum)', '(value < maximum)'),
    ('key in (6, 8)', 'key in (6, 7)'),
    ('key in (9, 0xB)', 'key in (9, 0xA)'),
    ('key in (0xA, 0xC)', 'key in (0xA, 0xB)'),
    ('            value = 1\n', '            value = 0\n'),
    ('            value = maximum\n', '            value = maximum - 1\n'),
    ('key = _word(ds, 0xDE88)', 'key = ds[0xDE88]'),
    ('        if _word(ds, 0xF872) != PRINTER:', '        if ds[0xF872] != PRINTER:'),
    ("                    ds[0xDE88] = 0xCD", "                    ds[0xDE88] = 0xCC"),
    ("                    ds[0xDF02:0xDF04] = b'\\0\\0'", "                    ds[0xDF02:0xDF04] = b'\\0\\1'"),
    ("                    calls.append(('0568',))\n", "                    calls.append(('0598',))\n"),
    ('                    while row <= last_row:', '                    while row < last_row:'),
    ('                        while column <= last_column:', '                        while column < last_column:'),
    ('                            if ok:\n                                calls.append', '                            if True:\n                                calls.append'),
    ('                    if not ok:\n', '                    if True:\n'),
    ("2 * column - 0xA2", "2 * column - 0xA0"),
    ("row * 0xA0", "row * 0x50"),
    ("first_column, last_column, first_row, last_row = (a & 0xFF for a in args)", "first_column, last_column, first_row, last_row = (a for a in args)"),
    ("first_column, last_column, first_row, last_row = (a & 0xFF for a in args)", "last_column, first_column, first_row, last_row = (a & 0xFF for a in args)"),
    ("first_column, last_column, first_row, last_row = (a & 0xFF for a in args)", "first_column, last_column, last_row, first_row = (a & 0xFF for a in args)"),
]


def _mutant_cap(old_limit):
    """The address-space cap for one mutant: 6 GiB above what the process already maps (the tests before it in a CI chunk can leave it large), never above the limits already set."""
    size = 0
    with open('/proc/self/status') as status:
        for line in status:
            if line.startswith('VmSize:'):
                size = int(line.split()[1]) * 1024
    cap = size + (6 << 30)
    for limit in old_limit:
        if limit != resource.RLIM_INFINITY:
            cap = min(cap, limit)
    return cap



@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (_mutant_cap(old_limit), old_limit[1]))      # a wrong reading may never end the loop: the model grows without bound and fails with MemoryError
    try:
        found = check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []
    except MemoryError:                     # a runaway mutant: the rule is found wrong (the real rule stays far below the cap)
        found = True
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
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
