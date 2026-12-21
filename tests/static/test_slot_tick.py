"""T396 (F391): the slot choice `0AB9:9882`, the kind `1B55:4E81` and the match tick `0AB9:7A02`: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t396_check", ROOT / "runs/T396/check.py")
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
    assert check.build_state(check.call('7A02', (), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('DS = 0x2864', 'DS = 0x2865'),
    ('SS = 0x9000', 'SS = 0x9001'),
    ('BP = 0xFFE4', 'BP = 0xFFE2'),
    ('PLAYERS = 0x20', 'PLAYERS = 0x21'),
    ('GROUP = 7', 'GROUP = 6'),
    ('POSITION = 6', 'POSITION = 5'),
    ('KIND_TABLES = 0xBF6', 'KIND_TABLES = 0xBF7'),
    ('SLOT_OF = 0xD076', 'SLOT_OF = 0xD077'),
    ('SUBSTRING = 0xD9A', 'SUBSTRING = 0xD9B'),
    ('THREE = 0x12BA', 'THREE = 0x12BB'),
    ('KINDS = 0x129E', 'KINDS = 0x129F'),
    ('ROW = 14', 'ROW = 13'),
    ('ACTIVE, HALF, SELECT = 0xCF53, 0xCF54, 0xD0BB', 'ACTIVE, HALF, SELECT = 0xCF54, 0xCF53, 0xD0BB'),
    ('LIMITS = 0xB2D', 'LIMITS = 0xB2E'),
    ('ROUND = 22', 'ROUND = 21'),
    ('BOUND = 0xCF51', 'BOUND = 0xCF52'),
    ('COUNTING = 0xCF47', 'COUNTING = 0xCF48'),
    ('LOOK = 0xCD08', 'LOOK = 0xCD09'),
    ('EXPECT = 0xA338', 'EXPECT = 0xA339'),
    ('TALLY = 0xD1C4', 'TALLY = 0xD1C5'),
    ('CURRENT = 0xCF46', 'CURRENT = 0xCF47'),
    ('SIDES = 0xD56', 'SIDES = 0xD57'),
    ('RECORDS = 0xCCEF', 'RECORDS = 0xCCF0'),
    ('RECORD_SIZE = 0x19', 'RECORD_SIZE = 0x18'),
    ('ORDER = 0xB17', 'ORDER = 0xB18'),
    ('LAST = 0xD09F', 'LAST = 0xD0A0'),
    ('STOP = 0xD074', 'STOP = 0xD075'),
    ('CLOCK = 0xD0BE', 'CLOCK = 0xD0BF'),
    ('        value = kind(args[0])', '        value = kind(args[0]) + 1'),
    ('    return players[(PLAYERS + number * 8 + field) & 0xFFFF]', '    return players[(PLAYERS + number * 8 + field + 1) & 0xFFFF]'),
    ('byte(THREE + number % 3)', 'byte(THREE + number % 2)'),
    ("        helper('0C6F', SS, BP - 0x112, position)", "        helper('0C6F', SS, BP - 0x111, position)"),
    ("        found = helper('0BFE', SS, BP - 0x112, DS, SUBSTRING)", "        found = helper('0BFE', DS, SUBSTRING, SS, BP - 0x112)"),
    ('        for j in range(1, byte(table) + 1):', '        for j in range(1, byte(table)):'),
    ('        for j in range(1, byte(table) + 1):', '        for j in range(0, byte(table) + 1):'),
    ('            slot = byte(SLOT_OF + byte(table + j))', '            slot = byte(SLOT_OF + j)'),
    ('            if found:\n', '            if not found:\n'),
    ('lst[(offset + 2 * slot - 2) & 0xFFFF] | lst[(offset + 2 * slot - 1) & 0xFFFF] << 8', 'lst[(offset + 2 * slot) & 0xFFFF] | lst[(offset + 2 * slot + 1) & 0xFFFF] << 8'),
    ('lst[(offset + 2 * slot - 2) & 0xFFFF] | lst[(offset + 2 * slot - 1) & 0xFFFF] << 8', 'lst[(offset + 2 * slot - 2) & 0xFFFF]'),
    ('                if kind(member) != int(found > 3):', '                if kind(member) != int(found > 2):'),
    ('                if kind(member) != int(found > 3):', '                if kind(member) != int(found > 4):'),
    ('                if kind(member) != int(found > 3):', '                if kind(member) == int(found > 3):'),
    ('            result = slot\n', '            result = slot\n            break\n'),
    ('                sel = int(bool(byte(HALF)) and not 1 <= byte(SELECT) <= 4)', '                sel = int(bool(byte(HALF)) or not 1 <= byte(SELECT) <= 4)'),
    ('                sel = int(bool(byte(HALF)) and not 1 <= byte(SELECT) <= 4)', '                sel = int(bool(byte(HALF)) and not 1 < byte(SELECT) <= 4)'),
    ('                sel = int(bool(byte(HALF)) and not 1 <= byte(SELECT) <= 4)', '                sel = int(bool(byte(HALF)) and not 1 <= byte(SELECT) < 4)'),
    ('                if byte(LIMITS + ROUND * sel + i) <= word(BOUND):', '                if byte(LIMITS + ROUND * sel + i) < word(BOUND):'),
    ('                if byte(LIMITS + ROUND * sel + i) <= word(BOUND):', '                if byte(LIMITS + ROUND * sel + i) <= byte(BOUND):'),
    ("                        look = helper('1ECC', DS, LOOK) & 0xFF", "                        look = helper('1ECC', DS, LOOK)"),
    ('                        positive = int(byte(COUNTING) < 0x80)', '                        positive = int(byte(COUNTING) < 0x7F)'),
    ('                        at = TALLY + 2 * int(byte(EXPECT + positive) == look)', '                        at = TALLY + 2 * int(byte(EXPECT + positive) != look)'),
    ('((word(at) + 1) & 0xFFFF)', '((word(at) + 1) & 0xFF)'),
    ("                    helper('7423', DS, CURRENT)", "                    helper('7423', DS, CURRENT + 1)"),
    ("                    side = int(not helper('1CD6') & 0xFF)", "                    side = int(helper('1CD6') & 0xFF)"),
    ("                    side = int(not helper('1CD6') & 0xFF)", "                    side = int(not helper('1CD6'))"),
    ('                    record = RECORDS + RECORD_SIZE * (byte(SIDES + side) + 1)', '                    record = RECORDS + RECORD_SIZE * byte(SIDES + side)'),
    ('                    if 1 <= byte(SELECT) <= 4:\n                        if not helper', '                    if 1 < byte(SELECT) <= 4:\n                        if not helper'),
    ("                        if not helper('1FB6', DS, record) & 0xFF:", "                        if helper('1FB6', DS, record) & 0xFF:"),
    ("                            if byte(record) != byte(CURRENT) or helper('207F', word(CURRENT), DS, record) & 0xFF:", "                            if byte(record) != byte(CURRENT) and helper('207F', word(CURRENT), DS, record) & 0xFF:"),
    ("helper('207F', word(CURRENT), DS, record)", "helper('207F', byte(CURRENT), DS, record)"),
    ("                    if not helper('46D4') & 0xFF:", "                    if helper('46D4') & 0xFF:"),
    ('                        for k in range(1, 0x17):', '                        for k in range(1, 0x16):'),
    ("                                helper('4DFF', DS, RECORDS + RECORD_SIZE * k)", "                                helper('4DFF', DS, RECORDS + RECORD_SIZE * (k - 1))"),
    ('            record = RECORDS + RECORD_SIZE * byte(ORDER + i)\n', '            record = RECORDS + RECORD_SIZE * byte(ORDER + i - 1)\n'),
    ("            if not helper('1CA1', DS, record) & 0xFF:", "            if helper('1CA1', DS, record) & 0xFF:"),
    ('            if byte(ORDER + i) == byte(LAST):', '            if byte(ORDER + i) != byte(LAST):'),
    ("            helper('0A16', DS, CURRENT)", "            helper('0A16', DS, CURRENT + 2)"),
    ('            if byte(STOP):\n                break', '            if not byte(STOP):\n                break'),
    ('                if word(CLOCK):', '                if word(CLOCK) > 1:'),
    ('(word(CLOCK) - 2)', '(word(CLOCK) - 1)'),
    ('            i += 1\n', '            i += 2\n'),
    ('        i = 0\n        while True:', '        i = 1\n        while True:'),
    ('            if i == 0x16:', '            if i == 0x17:'),
    ('            if i == 0x16:', '            if i == 0x15:'),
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
