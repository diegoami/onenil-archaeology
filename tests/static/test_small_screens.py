"""T300 (F295): the small screens `0006:0645`, `0006:0685`, `0006:144B` and `01EF:1FF2`: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t300_check", ROOT / "runs/T300/check.py")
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
    assert check.build_state(check.call('144B', (), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('TEAMS, TABLE, CAL = 0xD7C2, 0xD7D2, 0xD7CA', 'TEAMS, TABLE, CAL = 0xD7D2, 0xD7C2, 0xD7CA'),
    ('TEAMS, TABLE, CAL = 0xD7C2, 0xD7D2, 0xD7CA', 'TEAMS, TABLE, CAL = 0xD7C2, 0xD7D2, 0xD7BE'),
    ('MANAGER_CLUB = 0xDCB9', 'MANAGER_CLUB = 0xDCBA'),
    ('CLUB_IDS = 0xD7D5', 'CLUB_IDS = 0xD7D6'),
    ('KEY = 0xDE88', 'KEY = 0xDE89'),
    ('BUFFER = 0xDD5C', 'BUFFER = 0xDD58'),
    ('SCREEN = 0xFA0', 'SCREEN = 0xFA1'),
    ('(club * 0x3E & 0xFFFF) - 0x3E + 0x37) & 0xFFFF', '(club * 0x3E & 0xFFFF) - 0x3E + 0x36) & 0xFFFF'),
    ('(club * 0x3E & 0xFFFF) - 0x3E + 0x37) & 0xFFFF', '(club * 0x3E & 0xFFFF) - 0x3D + 0x37) & 0xFFFF'),
    ("calls.append(('052F', ('ds', BUFFER), ('ds', 0x7148)))", "calls.append(('052F', ('ds', BUFFER), ('ds', 0x7149)))"),
    ("calls.append(('07C9', 0, reg['table'][(table + 4) & 0xFFFF]))", "calls.append(('07C9', 0, reg['table'][(table + 3) & 0xFFFF]))"),
    ("calls.append(('041B', 0x4F, ('ss',), 0x19, 0x4E, ('ds', BUFFER)))", "calls.append(('041B', 0x4E, ('ss',), 0x19, 0x4E, ('ds', BUFFER)))"),
    ("calls.append(('041B', 0x4F, ('ss',), 0x19, 0x4E, ('ds', BUFFER)))", "calls.append(('041B', 0x4F, ('ss',), 0x4E, 0x19, ('ds', BUFFER)))"),
    ("calls.append(('052F', ('ds', BUFFER), ('ds', 0x5066)))", "calls.append(('052F', ('ds', BUFFER), ('ds', 0x5067)))"),
    ("flag = reg['table'][(table + reg['table'][(table + 4) & 0xFFFF] + 0x18) & 0xFFFF]", "flag = reg['table'][(table + reg['table'][(table + 4) & 0xFFFF] + 0x17) & 0xFFFF]"),
    ("flag = reg['table'][(table + reg['table'][(table + 4) & 0xFFFF] + 0x18) & 0xFFFF]", "flag = reg['table'][(table + reg['table'][(table + 3) & 0xFFFF] + 0x18) & 0xFFFF]"),
    ("        if flag == 0:\n            calls.append(('052F', ('ds', BUFFER), ('ds', 0x516E)))", "        if flag != 0:\n            calls.append(('052F', ('ds', BUFFER), ('ds', 0x516E)))"),
    ("calls.append(('052F', ('ds', BUFFER), ('ds', 0x516E)))", "calls.append(('052F', ('ds', BUFFER), ('ds', 0x516F)))"),
    ("calls.append(('052F', ('ds', BUFFER), ('ds', 0x55D6)))", "calls.append(('052F', ('ds', BUFFER), ('ds', 0x55D7)))"),
    ('c0ee3(flag, 0xE, 0x1D)', 'c0ee3(flag, 0xE, 0x1C)'),
    ('c0ee3(flag, 0xE, 0x1D)', 'c0ee3(flag, 0xF, 0x1D)'),
    ('page, cursor = 1, 1', 'page, cursor = 1, 0'),
    ('page, cursor = 1, 1', 'page, cursor = 0, 1'),
    ('if frame[FRAME + 6] == 4:', 'if frame[FRAME + 6] == 3:'),
    ('if frame[FRAME + 6] == 4:', 'if frame[FRAME + 5] == 4:'),
    ("week = reg['table'][table & 0xFFFF]", "week = reg['table'][(table + 1) & 0xFFFF]"),
    ('3 * (week + 1) - 0xB0) & 0xFFFF]', '3 * week - 0xB0) & 0xFFFF]'),
    ('3 * (week + 1) - 0xB0) & 0xFFFF]', '3 * (week + 1) - 0xAF) & 0xFFFF]'),
    ('(manager_club() * 0xAE & 0xFFFF)', '(manager_club() * 0xAD & 0xFFFF)'),
    ('            page = 0x11\n', '            page = 0x10\n'),
    ('        if club == 0:\n            page', '        if club == 1:\n            page'),
    ('ids = ds[CLUB_IDS + 1:CLUB_IDS + 0xB1]', 'ids = ds[CLUB_IDS + 1:CLUB_IDS + 0xB0]'),
    ('ids = ds[CLUB_IDS + 1:CLUB_IDS + 0xB1]', 'ids = ds[CLUB_IDS:CLUB_IDS + 0xB1]'),
    ('place = max([i for i, c in enumerate(ids, 1) if c == club], default=False)', 'place = min([i for i, c in enumerate(ids, 1) if c == club], default=False)'),
    ('page = (place - 1 >> 4 << 4) + 1', 'page = (place >> 4 << 4) + 1'),
    ('page = (place - 1 >> 4 << 4) + 1', 'page = (place - 1 >> 3 << 3) + 1'),
    ('cursor = (place - 1) % 16 + 1', 'cursor = (place - 1) % 15 + 1'),
    ('cursor = (place - 1) % 16 + 1', 'cursor = place % 16 + 1'),
    ('page, 0, cursor', 'page, 1, cursor'),
    ('row = ds[0x212 + (g >= 3)]', 'row = ds[0x212 + (g >= 2)]'),
    ('row = ds[0x212 + (g >= 3)]', 'row = ds[0x212 + (g > 3)]'),
    ('col = ds[0x214 + g]', 'col = ds[0x215 + g]'),
    ("ds[0xA23C + g], ('ds', 0xDCE6 + 16 * g), row - 1 & 0xFFFF, col", "ds[0xA23D + g], ('ds', 0xDCE6 + 16 * g), row - 1 & 0xFFFF, col"),
    ("('ds', 0xDCE6 + 16 * g), row - 1 & 0xFFFF, col", "('ds', 0xDCE6 + 15 * g), row - 1 & 0xFFFF, col"),
    ("('ds', 0xDCE6 + 16 * g), row - 1 & 0xFFFF, col", "('ds', 0xDCE6 + 16 * g), row & 0xFFFF, col"),
    ('for g in range(5):', 'for g in range(4):'),
    ('for k in range(1, 7):', 'for k in range(1, 6):'),
    ('for k in range(1, 7):', 'for k in range(0, 7):'),
    ("club = reg['grid'][(goff + 6 * g + k - 1) & 0xFFFF]", "club = reg['grid'][(goff + 6 * g + k) & 0xFFFF]"),
    ("club = reg['grid'][(goff + 6 * g + k - 1) & 0xFFFF]", "club = reg['grid'][(goff + 5 * g + k - 1) & 0xFFFF]"),
    ('                        row += 1\n', '                        pass\n'),
    ("reg['teams'][record(club)] = g\n", "reg['teams'][record(club)] = g + 1\n"),
    ("reg['teams'][record(club)] = level", "reg['teams'][record(club)] = 0"),
    ('ds[KEY] = 6 if key in (2, 0xC) else', 'ds[KEY] = 6 if key in (2, 0xD) else'),
    ('else 5 if key == 0xB or 0xE <= key <= 0xF else key', 'else 5 if key == 0xA or 0xE <= key <= 0xF else key'),
    ('else 5 if key == 0xB or 0xE <= key <= 0xF else key', 'else 5 if key == 0xB or 0xE <= key <= 0x10 else key'),
    ('else 5 if key == 0xB or 0xE <= key <= 0xF else key', 'else 5 if key == 0xB or 0xD <= key <= 0xF else key'),
    ('            if ds[KEY] != 0xD:', '            if ds[KEY] != 0xE:'),
    ("calls.append(('052F', ('ds', BUFFER), ('ds', 0x5A76)))", "calls.append(('052F', ('ds', BUFFER), ('ds', 0x5A77)))"),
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
