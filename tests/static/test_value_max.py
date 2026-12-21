"""T364 (F359): the seasonal value `1B55:4E0C`, the long maximum `24BC:04C0` and the squad step `1998:16B1`: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t364_check", ROOT / "runs/T364/check.py")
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
    assert check.build_state(check.call('04C0', (0, 5, 0, 3), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('PLAYERS, EXTRA, GAME, CAL = 0xD7BA, 0xD7BE, 0xD7D2, 0xD7CA', 'PLAYERS, EXTRA, GAME, CAL = 0xD7BE, 0xD7BA, 0xD7D2, 0xD7CA'),
    ('PLAYERS, EXTRA, GAME, CAL = 0xD7BA, 0xD7BE, 0xD7D2, 0xD7CA', 'PLAYERS, EXTRA, GAME, CAL = 0xD7BA, 0xD7BE, 0xD7CA, 0xD7D2'),
    ('MANAGER_CLUB = 0xDCB9', 'MANAGER_CLUB = 0xDCBA'),
    ('    return min(max(signed(value, 1), 1), 0x20)', '    return min(max(signed(value, 1), 0), 0x20)'),
    ('    return min(max(signed(value, 1), 1), 0x20)', '    return min(max(signed(value, 1), 1), 0x1F)'),
    ('    return min(max(signed(value, 1), 1), 0x20)', '    return min(max(value & 0xFF, 1), 0x20)'),
    ('        first = signed(args[0] << 16 | args[1], 4)', '        first = (args[0] << 16 | args[1])'),
    ('        second = signed(args[2] << 16 | args[3], 4)', '        second = (args[2] << 16 | args[3])'),
    ('        value = max(first, second) & 0xFFFFFFFF', '        value = min(first, second) & 0xFFFFFFFF'),
    ('        first = signed(args[0] << 16 | args[1], 4)', '        first = signed(args[1] << 16 | args[0], 4)'),
    ('        if age < 0x12:\n            value', '        if age <= 0x12:\n            value'),
    ("max(reg['players'][(record + 5) & 0xFFFF] - 1 - 3 * (0x12 - age), 0) & 0xFF", "max(reg['players'][(record + 5) & 0xFFFF] - 1 - 2 * (0x12 - age), 0) & 0xFF"),
    ("max(reg['players'][(record + 5) & 0xFFFF] - 1 - 3 * (0x12 - age), 0) & 0xFF", "max(reg['players'][(record + 5) & 0xFFFF] - 3 * (0x12 - age), 0) & 0xFF"),
    ("max(reg['players'][(record + 5) & 0xFFFF] - 1 - 3 * (0x12 - age), 0) & 0xFF", "(reg['players'][(record + 5) & 0xFFFF] - 1 - 3 * (0x12 - age)) & 0xFF"),
    ("(reg['players'][(record + 5) & 0xFFFF] - (reg['players'][(record + 3) & 0xFFFF] & 1)) & 0xFF", "(reg['players'][(record + 5) & 0xFFFF] - (reg['players'][(record + 3) & 0xFFFF] >> 7)) & 0xFF"),
    ("(reg['players'][(record + 5) & 0xFFFF] - (reg['players'][(record + 3) & 0xFFFF] & 1)) & 0xFF", "(reg['players'][(record + 5) & 0xFFFF] - (reg['players'][(record + 2) & 0xFFFF] & 1)) & 0xFF"),
    ('        if club:\n            game', '        if not club:\n            game'),
    ('(club * 0xAE & 0xFFFF) + (week * 3 & 0xFFFF) - 0xB0', '(club * 0xAE & 0xFFFF) + (week * 3 & 0xFFFF) - 0xB1'),
    ('            match = 1 if opponent else 0', '            match = 1 if opponent == 0 else 0'),
    ('            for k in range(1, 0x15):', '            for k in range(1, 0x14):'),
    ('            for k in range(1, 0x15):', '            for k in range(2, 0x15):'),
    ("u16(reg['table'], game + (m * 0x28 & 0xFFFF) + 2 * k + 0x2E)", "u16(reg['table'], game + (m * 0x28 & 0xFFFF) + 2 * k + 0x2C)"),
    ("                if reg['extra'][(other + 8) & 0xFFFF] == 0:", "                if reg['extra'][(other + 8) & 0xFFFF] != 0:"),
    ("                    reg['extra'][(other + 6) & 0xFFFF] = clamp(form - 1)", "                    reg['extra'][(other + 6) & 0xFFFF] = clamp(form + 1)"),
    ('                    table = ds[(0xD74 + young) & 0xFFFF]', '                    table = ds[(0xD74 + 1 - young) & 0xFFFF]'),
    ("                    stub('232A:076D', table)\n                    drawn = answer('232A:076D') & 0xFFFF\n                    stub('232A:076D', 2)\n                    second = answer('232A:076D') & 0xFFFF", "                    stub('232A:076D', 2)\n                    second = answer('232A:076D') & 0xFFFF\n                    stub('232A:076D', table)\n                    drawn = answer('232A:076D') & 0xFFFF"),
    ('clamp(form + second - drawn)', 'clamp(form + drawn - second)'),
    ("                if young:\n                    stub('1998:14A5', word, match)", "                if not young:\n                    stub('1998:14A5', word, match)"),
    ("                    stub('1998:14A5', word, 0 if match else 1)", "                    stub('1998:14A5', word, match)"),
    ("                    stub('1998:154E', word, young)", "                    stub('1998:154E', word, 1 - young)"),
    ("                    stub('1998:12BE', word)", "                    stub('1998:12BE', word + 1)"),
    ("                if match:\n                    stub('1998:154E'", "                if not match:\n                    stub('1998:154E'"),
    ("                young = 1 if reg['players'][(record + 1) & 0xFFFF] < 0x12 else 0", "                young = 1 if reg['players'][(record + 1) & 0xFFFF] <= 0x12 else 0"),
    ("            week = reg['table'][game & 0xFFFF]", "            week = reg['table'][(game + 1) & 0xFFFF]"),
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
