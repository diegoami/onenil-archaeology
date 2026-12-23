"""T282 (F277): the routines `1B55:2ACF`, `1EF4`, `3714`, `680B`, `0006:0112` and `0AB9:9702`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest
from fast_mutants import first_difference

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t282_check", ROOT / "runs/T282/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_15.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_15.asm']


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
    assert check.build_state(check.call('0112', (), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('ds[0xDD64], ds[0xDD65] = 0x0F, 0', 'ds[0xDD64], ds[0xDD65] = 0x0E, 0'),
    ('ds[0xDD64], ds[0xDD65] = 0x0F, 0', 'ds[0xDD64], ds[0xDD65] = 0x0F, 1'),
    ('TEAMS, TABLE, PLAYERS, P8, KINDS = 0xD7C2, 0xD7D2, 0xD7BE, 0xD7BA, 0xDCD4', 'TEAMS, TABLE, PLAYERS, P8, KINDS = 0xD7C2, 0xD7D2, 0xD7BA, 0xD7BE, 0xDCD4'),
    ('NAMES = 0xDCCC', 'NAMES = 0xDCD4'),
    ("c1ef4(u16(reg['table'], u16(ds, TABLE) + 2 * fw(6) + 3), 0x19, 1)", "c1ef4(u16(reg['table'], u16(ds, TABLE) + 2 * fw(6) + 3), 0x19, 2)"),
    ("c1ef4(u16(reg['table'], u16(ds, TABLE) + 2 * fw(6) + 3), 0x19, 1)", "c1ef4(u16(reg['table'], u16(ds, TABLE) + 2 * fw(6) + 2), 0x19, 1)"),
    ("c1ef4(u16(reg['table'], u16(ds, TABLE) + 2 * fw(6) + 3), 0x19, 1)", "c1ef4(u16(reg['table'], u16(ds, TABLE) + 2 * fw(4) + 3), 0x19, 1)"),
    ("c1ef4(u16(reg['table'], u16(ds, TABLE) + 2 * fw(6) + 3), 0x19, 1)", "c1ef4(u16(reg['table'], u16(ds, TABLE) + fw(6) + 3), 0x19, 1)"),
    ("calls.append(('0C6F', (w & 0xFF00) | reg['kinds'][(u16(ds, KINDS) + w) & 0xFFFF]))", "calls.append(('0C6F', reg['kinds'][(u16(ds, KINDS) + w) & 0xFFFF]))"),
    ("calls.append(('0C6F', (w & 0xFF00) | reg['kinds'][(u16(ds, KINDS) + w) & 0xFFFF]))", "calls.append(('0C6F', (w & 0xFF00) | reg['kinds'][(u16(ds, KINDS) + w + 1) & 0xFFFF]))"),
    ("calls.append(('039D', ('ss',), a8 & 0xFF, a6 & 0xFF, ('ds', BUFFER)))", "calls.append(('039D', ('ss',), a8 & 0xFF, a8 & 0xFF, ('ds', BUFFER)))"),
    ("calls.append(('039D', ('ss',), a8 & 0xFF, a6 & 0xFF, ('ds', BUFFER)))", "calls.append(('039D', ('ss',), a8, a6, ('ds', BUFFER)))"),
    ('(u16(ds, NAMES) + w * 0xB) & 0xFFFF), (w * 0xB) & 0xFF00 | a8 & 0xFF, (a6 + 2) & 0xFFFF', '(u16(ds, NAMES) + w * 0xA) & 0xFFFF), (w * 0xB) & 0xFF00 | a8 & 0xFF, (a6 + 2) & 0xFFFF'),
    ('(u16(ds, NAMES) + w * 0xB) & 0xFFFF), (w * 0xB) & 0xFF00 | a8 & 0xFF, (a6 + 2) & 0xFFFF', '(u16(ds, NAMES) + w * 0xB) & 0xFFFF), a8 & 0xFF, (a6 + 2) & 0xFFFF'),
    ('(u16(ds, NAMES) + w * 0xB) & 0xFFFF), (w * 0xB) & 0xFF00 | a8 & 0xFF, (a6 + 2) & 0xFFFF', '(u16(ds, NAMES) + w * 0xB) & 0xFFFF), (w * 0xB) & 0xFF00 | a8 & 0xFF, (a6 + 1) & 0xFFFF'),
    ('(u16(ds, NAMES) + w * 0xB) & 0xFFFF), (w * 0xB) & 0xFF00 | a8 & 0xFF, (a6 + 2) & 0xFFFF', '(u16(ds, NAMES) + w * 0xB) & 0xFFFF), (w * 0xB) & 0xFF00 | a8 & 0xFF, (a6 + 2)'),
    ('for i in range(1, 21):', 'for i in range(1, 20):'),
    ('for i in range(1, 21):', 'for i in range(1, 22):'),
    ("if w and reg['p8']", "if reg['p8']"),
    ('(w << 3 & 0xFFFF) + 1) & 0xFFFF] > 0x11:', '(w << 3 & 0xFFFF) + 1) & 0xFFFF] >= 0x11:'),
    ('(w << 3 & 0xFFFF) + 1) & 0xFFFF] > 0x11:', '(w << 3 & 0xFFFF) + 1) & 0xFFFF] > 0x12:'),
    ('(w << 3 & 0xFFFF) + 1) & 0xFFFF] > 0x11:', '(w << 3 & 0xFFFF) + 0) & 0xFFFF] > 0x11:'),
    ('(w << 3 & 0xFFFF) + 1) & 0xFFFF] > 0x11:', '(w << 4 & 0xFFFF) + 1) & 0xFFFF] > 0x11:'),
    ("reg['players'][(at + 0xC) & 0xFFFF] > 0 and", "reg['players'][(at + 0xC) & 0xFFFF] > 1 and"),
    ("reg['players'][(at + 0xC) & 0xFFFF] > 0 and", "reg['players'][(at + 0xB) & 0xFFFF] > 0 and"),
    ("reg['players'][(at + 0xD) & 0xFFFF] != 2:", "reg['players'][(at + 0xD) & 0xFFFF] != 3:"),
    ("reg['players'][(at + 0xD) & 0xFFFF] = 2", "reg['players'][(at + 0xD) & 0xFFFF] = 3"),
    ('at = u16(ds, PLAYERS) + (w * 15 & 0xFFFF)', 'at = u16(ds, PLAYERS) + (w * 16 & 0xFFFF)'),
    ("frame[FRAME - 2:FRAME] = ((fw(-2) + 1) & 0xFFFF).to_bytes(2, 'little')", "frame[FRAME - 2:FRAME] = ((fw(-2) + 1) & 0xFF).to_bytes(2, 'little')"),
    ("frame[FRAME - 2:FRAME] = ((fw(-2) + 1) & 0xFFFF).to_bytes(2, 'little')", "frame[FRAME - 4:FRAME - 2] = ((fw(-4) + 1) & 0xFFFF).to_bytes(2, 'little')"),
    ("calls.append(('6170', fw(-2), a8, a6))", "calls.append(('6170', fw(-2), a6, a8))"),
    ('at = (u16(ds, TEAMS) + (fw(-2) * 0x3E & 0xFFFF) - 0xC) & 0xFFFF', 'at = (u16(ds, TEAMS) + (fw(-2) * 0x3E & 0xFFFF) - 0xB) & 0xFFFF'),
    ("reg['teams'][at] = (reg['teams'][at] + 1) & 0xFF", "reg['teams'][at] = reg['teams'][at] + 1 & 0x1FF"),
    ('ds[0xDCE0] = 2 if ds[0xDCE0] == 3 else 3', 'ds[0xDCE0] = 2 if ds[0xDCE0] == 2 else 3'),
    ('ds[0xDCE0] = 2 if ds[0xDCE0] == 3 else 3', 'ds[0xDCE0] = 2 if ds[0xDCE0] >= 3 else 3'),
    ('ds[0xDCE0] = 2 if ds[0xDCE0] == 3 else 3', 'ds[0xDCE0] = 3 if ds[0xDCE0] == 3 else 2'),
    ("calls.append(('052F', ('ds', BUFFER), ('ds', 0x4F20)))", "calls.append(('052F', ('ds', BUFFER), ('ds', 0x4F21)))"),
    ('        if w6 & 0xFF:', '        if w6:'),
    ('        if w6 & 0xFF:', '        if w6 & 0xFF00:'),
    ('            ah = 0\n', "            ah = st['ax'] >> 8\n"),
    ("calls.append(('345A', w8, ah << 8 | w6 & 0xFF))", "calls.append(('345A', w8, ah << 8 | w6))"),
    ("calls.append(('345A', w8, ah << 8 | w6 & 0xFF))", "calls.append(('345A', w6, ah << 8 | w8 & 0xFF))"),
    ('(u16(ds, TEAMS) + (w8 * 0x3E & 0xFFFF) + 0xFFC2) & 0xFFFF', '(u16(ds, TEAMS) + (w8 * 0x3E & 0xFFFF) + 0xFFC3) & 0xFFFF'),
    ('(u16(ds, TEAMS) + (w8 * 0x3E & 0xFFFF) + 0xFFC2) & 0xFFFF', '(u16(ds, TEAMS) + (w8 * 0x3C & 0xFFFF) + 0xFFC2) & 0xFFFF'),
    ('far(u16(ds, TEAMS + 2),', 'far(u16(ds, TEAMS),'),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert first_difference(check, mutated_model(old, new), SMALL) != []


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
