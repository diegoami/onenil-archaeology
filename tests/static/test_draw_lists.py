"""T306 (F301): the draw-list routines `06E8:0926`, `09AE` and `0A44`: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t306_check", ROOT / "runs/T306/check.py")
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
    assert check.build_state(check.call('09AE', (), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('TABLE, CAL = 0xD7D2, 0xD7CA', 'TABLE, CAL = 0xD7CA, 0xD7D2'),
    ('LIST = 0xD4FB', 'LIST = 0xD4FC'),
    ('CLUB_IDS = 0xD7D5', 'CLUB_IDS = 0xD7D6'),
    ('n = 2 if frame[FRAME + 8] in (0x25, 0x33) else 1', 'n = 2 if frame[FRAME + 8] in (0x25, 0x34) else 1'),
    ('n = 2 if frame[FRAME + 8] in (0x25, 0x33) else 1', 'n = 2 if frame[FRAME + 8] in (0x24, 0x33) else 1'),
    ('n = 2 if frame[FRAME + 8] in (0x25, 0x33) else 1', 'n = 2 if frame[FRAME + 6] in (0x25, 0x33) else 1'),
    ('n = 2 if frame[FRAME + 8] in (0x25, 0x33) else 1', 'n = 1 if frame[FRAME + 8] in (0x25, 0x33) else 2'),
    ('count = fw(-4)\n        for i in range(1, count + 1):', 'count = fw(-4)\n        for i in range(1, count):'),
    ('count = fw(-4)\n        for i in range(1, count + 1):', 'count = fw(-4)\n        for i in range(0, count + 1):'),
    ("calls.append(('4B1C', ds[(LIST + i) & 0xFFFF], n))", "calls.append(('4B1C', ds[(LIST + i) & 0xFFFF], i))"),
    ("calls.append(('4B1C', ds[(LIST + i) & 0xFFFF], n))", "calls.append(('4B1C', ds[(LIST + i + 1) & 0xFFFF], n))"),
    ('        if count == 2:', '        if count == 3:'),
    ('        if count == 2:', '        if count >= 2:'),
    ('(0xF if frame[FRAME + 6] == 3 else 0x11)', '(0x11 if frame[FRAME + 6] == 3 else 0xF)'),
    ('(0xF if frame[FRAME + 6] == 3 else 0x11)', '(0xF if frame[FRAME + 6] == 2 else 0x11)'),
    ('= ds[LIST + 1], ds[LIST + 2]', '= ds[LIST + 2], ds[LIST + 1]'),
    ('= ds[LIST + 1], ds[LIST + 2]', '= ds[LIST + 1], ds[LIST + 3]'),
    ('        put_fw(-4, 0x40)\n', '        put_fw(-4, 0x3F)\n'),
    ('        if frame[FRAME + 6] == 3:\n            for i in range(0x11, 0x51):', '        if frame[FRAME + 6] == 2:\n            for i in range(0x11, 0x51):'),
    ('for i in range(0x11, 0x51):', 'for i in range(0x10, 0x51):'),
    ('for i in range(0x11, 0x51):', 'for i in range(0x11, 0x50):'),
    ('ds[(LIST + i - 0x10) & 0xFFFF] = ds[(CLUB_IDS + i) & 0xFFFF]', 'ds[(LIST + i - 0x11) & 0xFFFF] = ds[(CLUB_IDS + i) & 0xFFFF]'),
    ("            for i in range(1, 0xB1):\n                club = ds[(CLUB_IDS + i) & 0xFFFF]\n                if ask('1B8E', club):", "            for i in range(1, 0xB0):\n                club = ds[(CLUB_IDS + i) & 0xFFFF]\n                if ask('1B8E', club):"),
    ('                    if count == fw(-4):\n                        break', '                    if count == fw(-4) + 1:\n                        break'),
    ('                    if count == fw(-4):\n                        break', '                    if count == 0x41:\n                        break'),
    ('        w8, w6 = args\n        put_fw(-4, w8)', '        w6, w8 = args\n        put_fw(-4, w8)'),
    ('        put_fw(-4, w8)\n        count = 0', '        count = 0'),
    ('at = u16(ds, CAL) + (club * 0xAE & 0xFFFF) + 3 * w6 + 0xFF4F', 'at = u16(ds, CAL) + (club * 0xAE & 0xFFFF) + 2 * w6 + 0xFF4F'),
    ('at = u16(ds, CAL) + (club * 0xAE & 0xFFFF) + 3 * w6 + 0xFF4F', 'at = u16(ds, CAL) + (club * 0xAE & 0xFFFF) + 3 * w6 + 0xFF50'),
    ('at = u16(ds, CAL) + (club * 0xAE & 0xFFFF) + 3 * w6 + 0xFF4F', 'at = u16(ds, CAL) + (club * 0xAD & 0xFFFF) + 3 * w6 + 0xFF4F'),
    ("reg['cal'][(at + 1) & 0xFFFF] != 0 and reg['cal'][at & 0xFFFF] == frame[FRAME + 6]", "reg['cal'][(at + 1) & 0xFFFF] != 0 or reg['cal'][at & 0xFFFF] == frame[FRAME + 6]"),
    ("reg['cal'][(at + 1) & 0xFFFF] != 0 and reg['cal'][at & 0xFFFF] == frame[FRAME + 6]", "reg['cal'][(at + 2) & 0xFFFF] != 0 and reg['cal'][at & 0xFFFF] == frame[FRAME + 6]"),
    ("reg['cal'][(at + 1) & 0xFFFF] != 0 and reg['cal'][at & 0xFFFF] == frame[FRAME + 6]", "reg['cal'][(at + 1) & 0xFFFF] != 0 and reg['cal'][at & 0xFFFF] == frame[FRAME + 8]"),
    ("                if ask('1735', club, w6):", "                if ask('1735', w6, club):"),
    ("                if ask('1735', club, w6):", "                if not ask('1735', club, w6):"),
    ('        c09ae()\n    else:', '        pass\n    else:'),
    ('return answers.pop(0) & 0xFF if answers else 0', 'return answers.pop(0) if answers else 0'),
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
