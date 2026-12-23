"""T469 (F464): two routines of unknown role (`0006:1E82`, `01EF:49EE`): the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t469_check", ROOT / "runs/T469/check.py")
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
    ('DS_SEG = 0x2864', 'DS_SEG = 0x2865'),
    ('PLACES, KINDS, BADGES = 0xD7D5, 0xA23C, 0xDCE6', 'PLACES, KINDS, BADGES = 0xD7D6, 0xA23C, 0xDCE6'),
    ('PLACES, KINDS, BADGES = 0xD7D5, 0xA23C, 0xDCE6', 'PLACES, KINDS, BADGES = 0xD7D5, 0xA23D, 0xDCE6'),
    ('PLACES, KINDS, BADGES = 0xD7D5, 0xA23C, 0xDCE6', 'PLACES, KINDS, BADGES = 0xD7D5, 0xA23C, 0xDCE7'),
    ("    calls.append(('052F', 0xDD5C, DS_SEG, 0x4E12, DS_SEG))", "    calls.append(('052F', 0xDD5C, DS_SEG, 0x4E13, DS_SEG))"),
    ('    club = ds[(PLACES + page) & 0xFFFF]', '    club = ds[(PLACES + page + 1) & 0xFFFF]'),
    ('rows[(club * 0x3E - 0x3E + 0x37) & 0xFFFF]', 'rows[(club * 0x3E + 0x37) & 0xFFFF]'),
    ('rows[(club * 0x3E - 0x3E + 0x37) & 0xFFFF]', 'rows[(club * 0x3E - 0x3E + 0x36) & 0xFFFF]'),
    ('kind = signed_byte(rows[', 'kind = (rows['),
    ("calls.append(('041B', 0xDD5C, DS_SEG, 3, 3,", "calls.append(('041B', 0xDD5C, DS_SEG, 3, 4,"),
    ("calls.append(('041B', 0xDD5C, DS_SEG, 3, 3,", "calls.append(('041B', 0xDD5C, DS_SEG, 4, 3,"),
    ('((kind << 4) + BADGES) & 0xFFFF', '((kind << 3) + BADGES) & 0xFFFF'),
    ('((0xFF00 if kind < 0 else 0) | ds[(kind + KINDS) & 0xFFFF])', '(ds[(kind + KINDS) & 0xFFFF])'),
    ('((0xFF00 if kind < 0 else 0) | ds[(kind + KINDS) & 0xFFFF])', '((0xFF00 if kind > 0 else 0) | ds[(kind + KINDS) & 0xFFFF])'),
    ('    if page + 15 < 0x10000:', '    if page + 15 <= 0x10000:'),
    ('    if page + 15 < 0x10000:', '    if page + 14 < 0x10000:'),
    ('    if page + 15 < 0x10000:', '    if page + 16 < 0x10000:'),
    ('        line = 5\n', '        line = 4\n'),
    ('        for place in range(page, page + 16):', '        for place in range(page, page + 15):'),
    ('        for place in range(page, page + 16):', '        for place in range(page + 1, page + 16):'),
    ('        for place in range(page, page + 16):', '        for place in range(page, page + 17):'),
    ("calls.append(('0EE3', 3, line,", "calls.append(('0EE3', 4, line,"),
    ('            line += 1', '            line += 2'),
    ('ds[(PLACES + place) & 0xFFFF]))\n            line', 'ds[(PLACES + place + 1) & 0xFFFF]))\n            line'),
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
