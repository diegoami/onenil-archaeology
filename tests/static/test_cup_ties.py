"""T328 (F323): the cup ties' winner `1B55:1735`, `1ADA` and `17F9`, `1A1C`, `1A8B`, `19CD`: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t328_check", ROOT / "runs/T328/check.py")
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
    assert check.build_state(check.call('1735', (2, 5), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('RES, CAL = 0xD7CE, 0xD7CA', 'RES, CAL = 0xD7CA, 0xD7CE'),
    ('(club * 0x3A & 0xFFFF) + week - 0x3B', '(club * 0x3B & 0xFFFF) + week - 0x3B'),
    ('(club * 0x3A & 0xFFFF) + week - 0x3B', '(club * 0x3A & 0xFFFF) + week - 0x3A'),
    ('(club * 0x3A & 0xFFFF) + week - 0x3B', '(club * 0x3A & 0xFFFF) + week'),
    ('(club * 0xAE & 0xFFFF) + (week * 3 & 0xFFFF) - 0xAF', '(club * 0xAE & 0xFFFF) + (week * 3 & 0xFFFF) - 0xB0'),
    ('(club * 0xAE & 0xFFFF) + (week * 3 & 0xFFFF) - 0xAF', '(club * 0xAD & 0xFFFF) + (week * 3 & 0xFFFF) - 0xAF'),
    ('(club * 0xAE & 0xFFFF) + (week * 3 & 0xFFFF) - 0xAF', '(club * 0xAE & 0xFFFF) + (week * 2 & 0xFFFF) - 0xAF'),
    ('return (result(club, wa) & 0xF) + (result(club, wb) & 0xF) & 0xFF, (result(club, wa) >> 4) + (result(club, wb) >> 4) & 0xFF', 'return (result(club, wa) >> 4) + (result(club, wb) >> 4) & 0xFF, (result(club, wa) & 0xF) + (result(club, wb) & 0xF) & 0xFF'),
    ('return (result(club, wa) & 0xF) + (result(club, wb) & 0xF) & 0xFF,', 'return (result(club, wa) & 0xF) + (result(club, wa) & 0xF) & 0xFF,'),
    ('(result(club, wa) >> 4) + (result(club, wb) >> 4) & 0xFF\n', '(result(club, wa) >> 4) + (result(club, wa) >> 4) & 0xFF\n'),
    ('    return w1 if venue(club, w1) & 0xF == k else w2', '    return w1 if venue(club, w1) & 0xF != k else w2'),
    ('    return w1 if venue(club, w1) & 0xF == k else w2', '    return w1 if venue(club, w2) & 0xF == k else w2'),
    ('    return w1 if venue(club, w1) & 0xF == k else w2', '    return w2 if venue(club, w1) & 0xF == k else w1'),
    ('    return w1 if venue(club, w1) & 0xF == k else w2', '    return w1 if venue(club, w1) >> 4 == k else w2'),
    ('        if f != a:\n            return 0', '        if f > a:\n            return 0'),
    ('        return 1 if result(club, week_of(club, w1, w2, 0)) & 0xF == result(club, week_of(club, w1, w2, 1)) >> 4 else 0', '        return 1 if result(club, week_of(club, w1, w2, 0)) & 0xF != result(club, week_of(club, w1, w2, 1)) >> 4 else 0'),
    ('        value = 1 if result(club, week) & 0xF > result(club, week) >> 4 or venue(club, week) >> 4 == 8 else 0', '        value = 1 if result(club, week) & 0xF >= result(club, week) >> 4 or venue(club, week) >> 4 == 8 else 0'),
    ('        value = 1 if result(club, week) & 0xF > result(club, week) >> 4 or venue(club, week) >> 4 == 8 else 0', '        value = 1 if result(club, week) & 0xF < result(club, week) >> 4 or venue(club, week) >> 4 == 8 else 0'),
    ('        value = 1 if result(club, week) & 0xF > result(club, week) >> 4 or venue(club, week) >> 4 == 8 else 0', '        value = 1 if result(club, week) & 0xF > result(club, week) >> 4 else 0'),
    ('        value = 1 if result(club, week) & 0xF > result(club, week) >> 4 or venue(club, week) >> 4 == 8 else 0', '        value = 1 if result(club, week) & 0xF > result(club, week) >> 4 or venue(club, week) >> 4 == 4 else 0'),
    ('        value = 1 if result(club, week) & 0xF > result(club, week) >> 4 or venue(club, week) >> 4 == 8 else 0', '        value = 1 if result(club, week) & 0xF > result(club, week) >> 4 or venue(club, week) & 0xF == 8 else 0'),
    ('        if f > a:\n            value = 1', '        if f >= a:\n            value = 1'),
    ('        elif f == a and result(club, week_of(club, w1, w2, 0)) & 0xF > result(club, week_of(club, w1, w2, 1)) >> 4:', '        elif f == a and result(club, week_of(club, w1, w2, 0)) & 0xF >= result(club, week_of(club, w1, w2, 1)) >> 4:'),
    ('        elif f == a and result(club, week_of(club, w1, w2, 0)) & 0xF > result(club, week_of(club, w1, w2, 1)) >> 4:', '        elif result(club, week_of(club, w1, w2, 0)) & 0xF > result(club, week_of(club, w1, w2, 1)) >> 4:'),
    ('        elif f == a and result(club, week_of(club, w1, w2, 0)) & 0xF > result(club, week_of(club, w1, w2, 1)) >> 4:', '        elif f == a and result(club, week_of(club, w1, w2, 1)) & 0xF > result(club, week_of(club, w1, w2, 0)) >> 4:'),
    ('        elif not level(club, w1, w2):', '        elif level(club, w1, w2):'),
    ('            value = 1 if venue(club, w2) >> 4 == 8 else 0', '            value = 1 if venue(club, w1) >> 4 == 8 else 0'),
    ('            value = 1 if venue(club, w2) >> 4 == 8 else 0', '            value = 1 if venue(club, w2) >> 4 == 4 else 0'),
    ('        frame[FRAME], frame[FRAME + 1] = goals(club, wa, wb)', '        frame[FRAME + 1], frame[FRAME] = goals(club, wa, wb)'),
    ('u16(frame, FRAME + 0xA), u16(frame, FRAME + 8), u16(frame, FRAME + 6), k)', 'u16(frame, FRAME + 0xA), u16(frame, FRAME + 6), u16(frame, FRAME + 8), k)'),
    ('u16(frame, FRAME + 0xA), u16(frame, FRAME + 8), u16(frame, FRAME + 6), k)', 'u16(frame, FRAME + 8), u16(frame, FRAME + 0xA), u16(frame, FRAME + 6), k)'),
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
