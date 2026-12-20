"""T440 (F435): `06E8:2FB1`, `1998:1394`, `1B55:3CE5`, `724A`, `53FB` and `24BC:0D3F` read as machine code: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t440_check", ROOT / "runs/T440/check.py")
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
    assert check.build_state(check.call('00CD', (), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('DS_SEG = 0x2864', 'DS_SEG = 0x2865'),
    ('SS_SEG = 0x9000', 'SS_SEG = 0x9001'),
    ('START = 0xFFF0', 'START = 0xFFEE'),
    ('PLAYERS_AT = 0xD7BA', 'PLAYERS_AT = 0xD7BE'),
    ('EXTRA_AT = 0xD7BE', 'EXTRA_AT = 0xD7BA'),
    ('PLIST_AT = 0xD7AA', 'PLIST_AT = 0xD7AB'),
    ('CFG_AT = 0xD7D2', 'CFG_AT = 0xD7D6'),
    ('KEY = 0xDE88', 'KEY = 0xDE89'),
    ('ENTER = 0xD ', 'ENTER = 0xA '),
    ('FLIP = 0x9A2A', 'FLIP = 0x9A2B'),
    ('TEXT = 0xDD5C', 'TEXT = 0xDD58'),
    ('PLANE = 0xDD58', 'PLANE = 0xDD5C'),
    ('ROLE = 6 ', 'ROLE = 7 '),
    ('SEED = 0xDE84', 'SEED = 0xDE88'),
    ('LIST_TABLE = 0x8708', 'LIST_TABLE = 0x8709'),
    ("SEGMENTS = {0x6000: 'players', 0x6400: 'extra'", "SEGMENTS = {0x6000: 'extra', 0x6400: 'players'"),
    ("0x5800: 'plist', 0x5000: 'cfg'", "0x5800: 'cfg', 0x5000: 'plist'"),
    ('        return (queue.get(stub) or [0]).pop(0) & 0xFFFF', '        return (queue.get(stub) or [0]).pop(0) & 0xFF'),
    ('        return regions[SEGMENTS[word(at + 2)]], (word(at) + index + add) & 0xFFFF', '        return regions[SEGMENTS[word(at + 2)]], (word(at) + index + add) & 0xFFFE'),
    ('        return regions[SEGMENTS[word(at + 2)]], (word(at) + index + add) & 0xFFFF', '        return regions[SEGMENTS[word(at + 2)]], (word(at) + index) & 0xFFFF'),
    ('        return word(at + 2), (word(at) + add) & 0xFFFF', '        return word(at + 2), (word(at) + add)'),
    ("            call('95B3', club)", "            call('95B3', club & 0xFF)"),
    ("            call('052F', seg1, off1, DS_SEG, TEXT)\n            call('052F', seg2, off2, DS_SEG, TEXT)", "            call('052F', seg2, off2, DS_SEG, TEXT)\n            call('052F', seg1, off1, DS_SEG, TEXT)"),
    ("            answer = call('724A', club, read(PLAYERS_AT, 8 * club, ROLE))", "            answer = call('724A', club, read(PLAYERS_AT, 8 * club, ROLE)) & 0xFF"),
    ("            letter = read(PLIST_AT, club, 0) | club & 0xFF00", "            letter = read(PLIST_AT, club, 0)"),
    ("            call('0C6F', answer, SS_SEG, buffer, letter)", "            call('0C6F', answer, SS_SEG, buffer + 1, letter)"),
    ("            call('041B', answer, SS_SEG, buffer, 7, 0x3B, DS_SEG, TEXT)", "            call('041B', answer, SS_SEG, buffer, 7, 0x3D, DS_SEG, TEXT)"),
    ("            call('44DC', SS_SEG, buffer, club)", "            call('44DC', SS_SEG, buffer, club & 0xFF)"),
    ("            call('039D', SS_SEG, buffer, 7, 0x3D, DS_SEG, TEXT)", "            call('039D', SS_SEG, buffer, 7, 0x3B, DS_SEG, TEXT)"),
    ("            call('0A12', *far(TEXT), *far(PLANE), 0xFA0)", "            call('0A12', *far(PLANE), *far(TEXT), 0xFA0)"),
    ("            call('0A12', *far(TEXT), *far(PLANE), 0xFA0)", "            call('0A12', *far(TEXT), *far(PLANE), 0xFA)"),
    ("        buffer = START - 2 * 5 - 2 - 2 - 0x104", "        buffer = START - 2 * 5 - 2 - 2 - 0x100"),
    ("        buffer = START - 2 * 3 - 2 - 2 - 0x24", "        buffer = START - 2 * 3 - 2 - 2 - 0x20"),
    ('            keys = queue.get(\'099B:key\') or []\n            if keys:\n                ds[KEY] = keys.pop(0) & 0xFF', '            keys = queue.get(\'099B:key\') or []\n            if keys:\n                ds[KEY] = keys.pop(0)'),
    ('            ds[FLIP] = 0 if ds[FLIP] else 1', '            ds[FLIP] = 1'),
    ('        ds[FLIP] = 0\n        while True:', '        while True:'),
    ("        write(EXTRA_AT, 15 * club, 8, 0)", "        write(EXTRA_AT, 15 * club, 9, 0)"),
    ("        wait = call('4E0C', club) & 0xFF", "        wait = call('4E0C', club)"),
    ("call('076D', (0x14 - wait) & 0xFFFF) & 0xFF)", "call('076D', 0x14 - wait) & 0xFF)"),
    ("call('076D', (0x14 - wait) & 0xFFFF) & 0xFF)", "call('076D', (0x14 - wait) & 0xFFFF))"),
    ("write(EXTRA_AT, 15 * club, 0xE,", "write(EXTRA_AT, 15 * club, 0xD,"),
    ("        if read(CFG_AT, 0, 0xF5):", "        if read(CFG_AT, 0, 0xF4):"),
    ("            call('052F', DS_SEG, 0x26D0, DS_SEG, TEXT)", "            call('052F', DS_SEG, 0x26D1, DS_SEG, TEXT)"),
    ("            call('0F3B', a8, 0x19, 0x31)\n            call('0EE3', a6, 0x19, 0x35)", "            call('0F3B', a6, 0x19, 0x31)\n            call('0EE3', a8, 0x19, 0x35)"),
    ("            call('3B02', a4, 0x19, 0x1D)", "            call('3B02', a4, 0x19, 0x1C)"),
    ("            call('01C2', *far(TEXT, 0xF00), *far(PLANE, 0xF00), 0xA0)", "            call('01C2', *far(TEXT, 0xF00), *far(PLANE, 0xE00), 0xA0)"),
    ("            call('0D94', SS_SEG, buffer, 2)\n            call('0795', SS_SEG, buffer)", "            call('0795', SS_SEG, buffer)\n            call('0D94', SS_SEG, buffer, 2)"),
    ("            call('0568')\n", ""),
    ("            call('0598')\n", ""),
    ("            value = 1\n    elif name == '724A':", "            value = 2\n    elif name == '724A':"),
    ("        if read(EXTRA_AT, 15 * club, 8) == 0:\n            value = 6", "        if read(EXTRA_AT, 15 * club, 8) == 0:\n            value = 5"),
    ("            if call('0259', 8, kind) & 0xFF or call('0259', 6, kind) & 0xFF:", "            if call('0259', 8, kind) & 0xFF and call('0259', 6, kind) & 0xFF:"),
    ("            if call('0259', 8, kind) & 0xFF or call('0259', 6, kind) & 0xFF:", "            if call('0259', 8, kind) or call('0259', 6, kind):"),
    ("            elif call('0259', 2, kind) & 0xFF:\n                value = 4", "            elif call('0259', 2, kind) & 0xFF:\n                value = 3"),
    ("                value = ds[(LIST_TABLE + b) & 0xFFFF]", "                value = ds[(LIST_TABLE + b) & 0xFF]"),
    ("        if call('4E0C', club) & 0xFF < 4:", "        if call('4E0C', club) & 0xFF <= 4:"),
    ("        if call('4E0C', club) & 0xFF < 4:", "        if call('4E0C', club) < 4:"),
    ("            call('53C6', club)", "            call('53C6', club & 0xFF)"),
    ("        mark = far(EXTRA_AT, 15 * club + 0xA)", "        mark = far(EXTRA_AT, 15 * club + 0xB)"),
    ("        if role in (0, 1, 3, 4):", "        if role in (0, 1, 3):"),
    ("        if role in (0, 1, 3, 4):", "        if role in (0, 1, 3, 4, 5):"),
    ("        elif role == 2:", "        elif role in (2, 5):"),
    ("            call('00D5', 5, *mark)\n            call('00D5', 1, *mark)", "            call('00D5', 1, *mark)\n            call('00D5', 5, *mark)"),
    ("            call('00D5', 6, *mark)\n            call('00D5', 2, *mark)", "            call('00D5', 2, *mark)\n            call('00D5', 6, *mark)"),
    ("        answer = call('0CDC', *far(SEED), 2)", "        answer = call('0CDC', *far(SEED), 1)"),
    ("        value = answer & 0xFF00 | (answer == 1)", "        value = answer & 0xFF00 | (answer & 0xFF == 1)"),
    ("        value = answer & 0xFF00 | (answer == 1)", "        value = answer & 0xFF00 | (answer == 2)"),
    ("        value = answer & 0xFF00 | (answer == 1)", "        value = (answer == 1)"),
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
