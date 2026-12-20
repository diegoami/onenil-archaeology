"""T380 (F375): the club selection `0AB9:9CAC` and the reset `0AB9:9EF3`: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t380_check", ROOT / "runs/T380/check.py")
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
    assert check.build_state(check.call('9EF3', (1,), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('CLUBS = 0x40', 'CLUBS = 0x41'),
    ('PLAYERS = 0x20', 'PLAYERS = 0x21'),
    ('EXTRA = 0x40', 'EXTRA = 0x41'),
    ('CLUB_SIZE = 0x3E', 'CLUB_SIZE = 0x3D'),
    ('COUNT = 0x32', 'COUNT = 0x31'),
    ('GROUP = 7', 'GROUP = 6'),
    ('RESET_BYTE = 0xA', 'RESET_BYTE = 0xB'),
    ('SCRATCH = 0xD076', 'SCRATCH = 0xD077'),
    ('SCRATCH_SIZE = 14', 'SCRATCH_SIZE = 13'),
    ('SCRATCH_SIZE = 14', 'SCRATCH_SIZE = 15'),
    ('            if slot(k):\n', '            if not slot(k):\n'),
    ('        for k in range(1, n + 1):\n            if slot(k):', '        for k in range(1, n):\n            if slot(k):'),
    ('        for k in range(1, n + 1):\n            if slot(k):', '        for k in range(0, n + 1):\n            if slot(k):'),
    ('                extra[EXTRA + slot(k) * 15 + RESET_BYTE] = 0', '                extra[EXTRA + slot(k) * 16 + RESET_BYTE] = 0'),
    ("        for k in range(12, n + 1):\n            helper('99C4', k, 'BP')", "        for k in range(12, n):\n            helper('99C4', k, 'BP')"),
    ("        for k in range(12, n + 1):\n            helper('99C4', k, 'BP')", "        for k in range(13, n + 1):\n            helper('99C4', k, 'BP')"),
    ("        for k in range(12, n + 1):\n            helper('99C4', k, 'BP')", "        for k in range(11, n + 1):\n            helper('99C4', k, 'BP')"),
    ("        helper('9B42', 'BP')\n", "        helper('9B42', 'BP')\n        helper('9B42', 'BP')\n"),
    ('            return not goalkeeper(12) or value_pair(12, k)', '            return goalkeeper(12) or value_pair(12, k)'),
    ('            return not goalkeeper(12) or value_pair(12, k)', '            return not goalkeeper(12) and value_pair(12, k)'),
    ('            if not goalkeeper(k):\n                return False', '            if goalkeeper(k):\n                return False'),
    ("            if helper('4F89', slot(12)) & 0xFF:", "            if helper('4F89', slot(12)) & 0xFE:"),
    ("            if helper('4F89', slot(12)) & 0xFF:", "            if helper('4F89', slot(12)):"),
    ('            vj = value(j)\n            return value(k) > vj', '            vk = value(k)\n            return vk > value(j)'),
    ('            return value(k) > vj', '            return value(k) >= vj'),
    ('            return value(k) > vj', '            return value(k) < vj'),
    ('        for j in (13, 14):', '        for j in (13,):'),
    ('        for j in (13, 14):', '        for j in (12, 13, 14):'),
    ('            for k in range(15, n + 1):\n                if goalkeeper(j)', '            for k in range(15, n):\n                if goalkeeper(j)'),
    ('            for k in range(15, n + 1):\n                if goalkeeper(j)', '            for k in range(16, n + 1):\n                if goalkeeper(j)'),
    ("                if goalkeeper(j) or helper('4F89', slot(j)) & 0xFF or (not goalkeeper(k) and value_pair(j, k)):", "                if helper('4F89', slot(j)) & 0xFF or goalkeeper(j) or (not goalkeeper(k) and value_pair(j, k)):"),
    ("                if goalkeeper(j) or helper('4F89', slot(j)) & 0xFF or (not goalkeeper(k) and value_pair(j, k)):", "                if goalkeeper(j) or helper('4F89', slot(j)) & 0xFF or (goalkeeper(k) and value_pair(j, k)):"),
    ("                if goalkeeper(j) or helper('4F89', slot(j)) & 0xFF or (not goalkeeper(k) and value_pair(j, k)):", "                if not goalkeeper(j) or helper('4F89', slot(j)) & 0xFF or (not goalkeeper(k) and value_pair(j, k)):"),
    ("                if goalkeeper(j) or helper('4F89', slot(j)) & 0xFF or (not goalkeeper(k) and value_pair(j, k)):", "                if goalkeeper(j) or helper('4F89', slot(j)) & 0xFF or (not goalkeeper(k) or value_pair(j, k)):"),
    ('        for k in range(15, n + 1):\n            if keeper(k):', '        for k in range(15, n):\n            if keeper(k):'),
    ('                swap(12, k)', '                swap(13, k)'),
    ('        return clubs[base + 2 * k - 2] | clubs[base + 2 * k - 1] << 8', '        return clubs[base + 2 * k - 2]'),
    ('        return clubs[base + 2 * k - 2] | clubs[base + 2 * k - 1] << 8', '        return clubs[base + 2 * k] | clubs[base + 2 * k + 1] << 8'),
    ('        return not players[PLAYERS + slot(k) * 8 + GROUP]', '        return players[PLAYERS + slot(k) * 8 + GROUP] == 1'),
    ("        return helper('4B4A', slot(k), 1)", "        return helper('4B4A', slot(k), 0)"),
    ('            clubs[x], clubs[y] = clubs[y], clubs[x]', '            clubs[x] = clubs[y]'),
    ('        for i in range(2):\n            x, y', '        for i in range(1):\n            x, y'),
    ('    base = CLUBS + CLUB_SIZE * club - CLUB_SIZE', '    base = CLUBS + CLUB_SIZE * club'),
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
