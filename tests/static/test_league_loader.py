"""T356 (F351): the league file loader `1B55:0730`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import resource
import signal
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t356_check", ROOT / "runs/T356/check.py")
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
    assert check.build_state(check.call('0730', (0,), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('PLAYERS, TABLE = 0xD7BA, 0xD7D2', 'PLAYERS, TABLE = 0xD7D2, 0xD7BA'),
    ('PLAYERS_SEG = 0x6000', 'PLAYERS_SEG = 0x6001'),
    ('BP = 0xFFE8', 'BP = 0xFFE6'),
    ('PLAYER_COUNT = 0xF50', 'PLAYER_COUNT = 0xF51'),
    ('PLAYER_COUNT = 0xF50', 'PLAYER_COUNT = 0xF4F'),
    ("    calls.append(('232A:0507', 0x10, 1, 0x50, 0x19, 0x19, DS_SEG, 0xDD5C))", "    calls.append(('232A:0507', 0x10, 1, 0x50, 0x19, 0x1A, DS_SEG, 0xDD5C))"),
    ('    if args[0] & 0xFF:', '    if args[0]:'),
    ('    if args[0] & 0xFF:', '    if not args[0] & 0xFF:'),
    ("    calls.append(('1B55:013C',))\n    calls.append(('1B55:0055', DS_SEG, 0xD68C))", "    calls.append(('1B55:0055', DS_SEG, 0xD68C))\n    calls.append(('1B55:013C',))"),
    ("    calls.append(('1B55:0055', DS_SEG, 0xD68C))", "    calls.append(('1B55:0055', DS_SEG, 0xD68D))"),
    ('(0xDCD8, 1), (0xDCDA, 2), (0xDCE0, 1), (0xD790, 2), (0xDCE6, 0x70)', '(0xDCD8, 1), (0xDCDA, 2), (0xDCE0, 1), (0xD790, 1), (0xDCE6, 0x70)'),
    ('(0xDCD8, 1), (0xDCDA, 2), (0xDCE0, 1), (0xD790, 2), (0xDCE6, 0x70)', '(0xDCD8, 1), (0xDCE0, 1), (0xDCDA, 2), (0xD790, 2), (0xDCE6, 0x70)'),
    ('(0xD7B2, 0xB00), (0xD7B6, 0xB0)', '(0xD7B2, 0xB00), (0xD7B6, 0xB1)'),
    ('    read(DS_SEG, 0xD7D6, 0xB0)', '    read(DS_SEG, 0xD7D6, 0xAF)'),
    ('(0xDCD4, 0x3E9), (0xDCCC, 0x2B03), (0xDCD0, 0x3E9)', '(0xDCD4, 0x3E9), (0xDCCC, 0x2B03), (0xDCD0, 0x3E8)'),
    ('    pool = (u16(ds, 0xD790) + 1) & 0xFFFF', '    pool = u16(ds, 0xD790)'),
    ("    calls.append(('24BC:1485', DS_SEG, 0xD7A2, pool))", "    calls.append(('24BC:1485', DS_SEG, 0xD7A3, pool))"),
    ('(0xD7A6, 0x1EA4), (0xD7AA, 0xF51), (0xD7AE, 0xF51)', '(0xD7A6, 0x1EA4), (0xD7AA, 0xF51), (0xD7AE, 0xF50)'),
    ('(0xD886, 0xB0), (0xD936, 0xB0), (0xDA96, 0x210), (0xD9E6, 0xB0)', '(0xD886, 0xB0), (0xD936, 0xB0), (0xDA96, 0x211), (0xD9E6, 0xB0)'),
    ('        read(segment, (offset + 8 * k + 1) & 0xFFFF, 1)\n        read(segment, (offset + 8 * k + 3) & 0xFFFF, 1)', '        read(segment, (offset + 8 * k + 3) & 0xFFFF, 1)\n        read(segment, (offset + 8 * k + 1) & 0xFFFF, 1)'),
    ('        read(segment, (offset + 8 * k + 1) & 0xFFFF, 1)', '        read(segment, (offset + 8 * k) & 0xFFFF, 1)'),
    ('        read(segment, (offset + 8 * k + 3) & 0xFFFF, 1)', '        read(segment, (offset + 8 * k + 2) & 0xFFFF, 1)'),
    ('    for k in range(1, PLAYER_COUNT + 1):', '    for k in range(0, PLAYER_COUNT):'),
    ("    calls.append(('24BC:1054',))", "    calls.append(('24BC:1055',))"),
    ('    fill = (u16(ds, TABLE) + 0xF2) & 0xFFFF', '    fill = (u16(ds, TABLE) + 0xF1) & 0xFFFF'),
    ("    for i in range(5):\n        reg['table']", "    for i in range(4):\n        reg['table']"),
    ("    calls.append(('232A:0507', 0x10, 0x1A, 0x3F, 0xE, 0x19, DS_SEG, 0xDD5C))", "    calls.append(('232A:0507', 0x10, 0x1A, 0x3F, 0xE, 0x18, DS_SEG, 0xDD5C))"),
    ("                reg['players'][(offset + i) & 0xFFFF] = (stream.pop(0) if stream else 0) & 0xFF", "                reg['players'][(offset + i) & 0xFFFF] = (stream.pop(0) if stream else 1) & 0xFF"),
    ("                reg['players'][(offset + i) & 0xFFFF] = (stream.pop(0) if stream else 0) & 0xFF", "                reg['players'][(offset + i) & 0xFFFF] = (stream.pop(0) if stream else 0) & 0x7F"),
    ('        if segment == PLAYERS_SEG:\n            for i in range(count):', '        if segment != PLAYERS_SEG:\n            for i in range(count):'),
]


def _mutant_cap(old_limit):
    """The address-space cap for one mutant: 6 GiB above what the process already maps (the tests before it in a CI chunk
    can leave it large), never above the limits already set (the #733 pattern)."""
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
    signal.signal(signal.SIGALRM, _timeout)
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (_mutant_cap(old_limit), old_limit[1]))      # a looping mutant fails with MemoryError, not an OOM kill
    signal.alarm(40)                        # a wrong reading of the quicksort's scans may never end: that too is a rule found wrong
    try:
        found = check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []
    except (MutantTimeout, MemoryError):
        found = True
    finally:
        signal.alarm(0)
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
