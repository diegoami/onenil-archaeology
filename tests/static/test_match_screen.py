"""T388 (F383): the match set-up's screen routine `1998:045C`: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t388_check", ROOT / "runs/T388/check.py")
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
    assert check.build_state(check.call('045C', (0, 0), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('DS = 0x2864', 'DS = 0x2865'),
    ('SS = 0x9000', 'SS = 0x9001'),
    ('CS = 0x1998', 'CS = 0x1999'),
    ('BP = 0xFFE6', 'BP = 0xFFE4'),
    ('SCREEN = 0xDD5C', 'SCREEN = 0xDD58'),
    ('SIZE = 0xFA0', 'SIZE = 0xFA1'),
    ('HALF_FLAG = 0xD18', 'HALF_FLAG = 0xD19'),
    ('COPY_A, COPY_B, TARGET = 0xD096, 0xD092, 0xD08E', 'COPY_A, COPY_B, TARGET = 0xD092, 0xD096, 0xD08E'),
    ('COPY_A, COPY_B, TARGET = 0xD096, 0xD092, 0xD08E', 'COPY_A, COPY_B, TARGET = 0xD096, 0xD092, 0xD092'),
    ('SHOWN = 0xDD58', 'SHOWN = 0xDD5C'),
    ('NO_HEAD = 0xD075', 'NO_HEAD = 0xD076'),
    ('FIXTURE = 0xD6E4', 'FIXTURE = 0xD6E5'),
    ('LINEUP = 0xD142', 'LINEUP = 0xD143'),
    ('TABLE_A, TABLE_B = 0xD66, 0xD64', 'TABLE_A, TABLE_B = 0xD64, 0xD66'),
    ('COLUMN = 0xD62', 'COLUMN = 0xD63'),
    ('ROW = 0xD60', 'ROW = 0xD61'),
    ('NUMBERS = 0xD0D2', 'NUMBERS = 0xD0D3'),
    ('GROUPS = 0xD0C8', 'GROUPS = 0xD0C9'),
    ('SLOTS = 0xD0E3', 'SLOTS = 0xD0E4'),
    ('KINDS = 0x8708', 'KINDS = 0x8709'),
    ('WRITE_WORD, WRITE_BYTE = 0xDD64, 0xDE88', 'WRITE_WORD, WRITE_BYTE = 0xDD65, 0xDE88'),
    ('WRITE_WORD, WRITE_BYTE = 0xDD64, 0xDE88', 'WRITE_WORD, WRITE_BYTE = 0xDD64, 0xDE89'),
    ('CLUB_SIZE = 0x3E', 'CLUB_SIZE = 0x3D'),
    ('    move(COPY_A if byte(HALF_FLAG) else COPY_B)', '    move(COPY_B if byte(HALF_FLAG) else COPY_A)'),
    ('    text(0x66B4 if head & 0xFF else 0x4EDA)', '    text(0x4EDA if head & 0xFF else 0x66B4)'),
    ('    text(0x66B4 if head & 0xFF else 0x4EDA)', '    text(0x66B4 if head else 0x4EDA)'),
    ('    text(0x35AC)', '    text(0x35AD)'),
    ("    helper('02DF', DS, SCREEN)", "    helper('02DF', SS, SCREEN)"),
    ('    if byte(NO_HEAD):\n        text(0x6188)', '    if not byte(NO_HEAD):\n        text(0x6188)'),
    ('        text(0x6188)', '        text(0x6189)'),
    ("        if helper('0273', word(FIXTURE + 2), game[OFFSETS['game']]) & 0xFF:", "        if helper('0273', word(FIXTURE), game[OFFSETS['game']]) & 0xFF:"),
    ("        if helper('0273', word(FIXTURE + 2), game[OFFSETS['game']]) & 0xFF:", "        if helper('0273', word(FIXTURE + 2), game[OFFSETS['game']]):"),
    ('        if word(LINEUP):\n            text(0x1B30)', '        if byte(LINEUP):\n            text(0x1B30)'),
    ('            text(0x1B30)', '            text(0x1B31)'),
    ("players[OFFSETS['players'] + number * 8 + 6])\n            helper('0C6F'", "players[OFFSETS['players'] + number * 8 + 7])\n            helper('0C6F'"),
    ("number & 0xFF00 | plist[OFFSETS['plist'] + number]", "plist[OFFSETS['plist'] + number]"),
    ("helper('041B', shown, SS, BP - 0x104, 0x16, 0x2B, DS, SCREEN)", "helper('041B', shown, SS, BP - 0x104, 0x16, 0x2C, DS, SCREEN)"),
    ("helper('44DC', SS, BP - 0x104, number)", "helper('44DC', SS, BP - 0x108, number)"),
    ("helper('039D', SS, BP - 0x104, 0x16, 0x2D, DS, SCREEN)", "helper('039D', SS, BP - 0x104, 0x17, 0x2D, DS, SCREEN)"),
    ('        for k in range(2):\n            for j in range(9):', '        for k in range(2):\n            for j in range(8):'),
    ('            for j in range(9):', '            for j in range(10):'),
    ("helper('07C9', SS, BP - 0x104, 0, byte(NUMBERS + 10 * k + j))", "helper('07C9', SS, BP - 0x104, 0, byte(NUMBERS + 9 * k + j))"),
    ('byte(TABLE_A + j), SS, BP - 0x104, j + 9, byte(TABLE_B + k)', 'byte(TABLE_A + j), SS, BP - 0x104, j + 8, byte(TABLE_B + k)'),
    ('byte(TABLE_A + j), SS, BP - 0x104, j + 9, byte(TABLE_B + k)', 'byte(TABLE_B + j), SS, BP - 0x104, j + 9, byte(TABLE_A + k)'),
    ("helper('03DB', DS, 0xD1C0, 0x13, 'BP')", "helper('03DB', DS, 0xD1C0, 0x14, 'BP')"),
    ("helper('03DB', DS, 0xD1C4, 0x14, 'BP')", "helper('03DB', DS, 0xD1C5, 0x14, 'BP')"),
    ('        club = word(FIXTURE + 2 * k)', '        club = word(FIXTURE + k)'),
    ("(OFFSETS['rec16'] + 16 * club - 16) & 0xFFFF", "(OFFSETS['rec16'] + 16 * club) & 0xFFFF"),
    ("helper('041B', byte(GROUPS + k), REGION_SEG['rec16']", "helper('041B', byte(GROUPS + 1), REGION_SEG['rec16']"),
    ('7, byte(ROW + k), DS, SCREEN)', '7, byte(ROW + 1), DS, SCREEN)'),
    ('        for m in range(1, 12):', '        for m in range(1, 11):'),
    ('        for m in range(1, 12):', '        for m in range(0, 12):'),
    ('            line = SLOTS + 33 * k + 3 * m', '            line = SLOTS + 32 * k + 3 * m'),
    ('            if not player:\n                continue', '            if player:\n                continue'),
    ("helper('0C6F', byte(KINDS + players[OFFSETS['players'] + player * 8 + 6]), SS, BP - 0x108,", "helper('0C6F', byte(KINDS + players[OFFSETS['players'] + player * 8 + 5]), SS, BP - 0x108,"),
    ("            helper('0BD2', CS, 0x455)", "            helper('0BD2', CS, 0x456)"),
    ("            helper('0BD2', SS, BP - 0x208)", "            helper('0BD2', SS, BP - 0x108)"),
    ('m + 0xB, byte(COLUMN + k), DS, SCREEN)\n            ds[WRITE_WORD]', 'm + 0xA, byte(COLUMN + k), DS, SCREEN)\n            ds[WRITE_WORD]'),
    ('            ds[WRITE_WORD], ds[WRITE_WORD + 1] = 4, 0', '            ds[WRITE_WORD], ds[WRITE_WORD + 1] = 4, 1'),
    ('            if quantity <= 0x80:', '            if quantity < 0x80:'),
    ('            if quantity <= 0x80:', '            if quantity <= 0x81:'),
    ("                if helper('5C6E', player, *club_pointer):", "                if not helper('5C6E', player, *club_pointer):"),
    ("                if helper('5C6E', player, *club_pointer):", "                if helper('5C6E', player, *club_pointer) & 0xFF:"),
    ("helper('039D', CS, 0x457, m + 0xB, byte(COLUMN + k) + 0xE, DS, SCREEN)", "helper('039D', CS, 0x457, m + 0xB, byte(COLUMN + k) + 0xD, DS, SCREEN)"),
    ("helper('039D', CS, 0x459, m + 0xB, byte(COLUMN + k) + 0xD, DS, SCREEN)", "helper('039D', CS, 0x459, m + 0xB, byte(COLUMN + k) + 0xE, DS, SCREEN)"),
    ("helper('07C9', SS, BP - 0x108, 0, quantity - 0x80)", "helper('07C9', SS, BP - 0x108, 0, quantity - 0x7F)"),
    ("helper('0283', SS, BP - 0x108, m + 0xB, byte(COLUMN + k) + 0x12, DS, SCREEN)", "helper('0283', SS, BP - 0x108, m + 0xB, byte(COLUMN + k) + 0x11, DS, SCREEN)"),
    ("    helper('0A12', *far(SCREEN), *far(SHOWN), SIZE)", "    helper('0A12', *far(SHOWN), *far(SCREEN), SIZE)"),
    ("    if end & 0xFF:\n        helper('099B')", "    if end:\n        helper('099B')"),
    ('    ds[WRITE_BYTE] = 0', '    ds[WRITE_BYTE] = 1'),
    ('    return word(at + 2), word(at)          # (segment, offset)', '    return word(at), word(at + 2)          # (segment, offset)'),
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
