"""T276 (F271): the career routines `01EF:3622`, `3930`, `39F7`, `3A21`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t276_check", ROOT / "runs/T276/check.py")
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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_16.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_16.asm']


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
    assert check.build_state(check.call('3622', (1,), ds={0xDE88: 9})[2])['ds'][0xDE88] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("TABLE, TEAMS = 0xD7D2, 0xD7C2", "TABLE, TEAMS = 0xD7C2, 0xD7D2"),
    ("SPECIAL = ('ds', 0x2B28)", "SPECIAL = ('ds', 0x2B29)"),
    ("KEY = 0xDE88", "KEY = 0xDE89"),
    ("SCREEN = 0xFA0", "SCREEN = 0xFA1"),
    ("u16(reg['table'], u16(ds, TABLE) + 2 * w + 3)", "u16(reg['table'], u16(ds, TABLE) + w + 3)"),
    ("u16(reg['table'], u16(ds, TABLE) + 2 * w + 3)", "u16(reg['table'], u16(ds, TABLE) + 2 * w + 2)"),
    ("start = ask('0D01', 0x50)", "start = ask('0D01', 0x4F)"),
    ("k = ds[(cur + 0xD7D5) & 0xFFFF]", "k = ds[(cur + 0xD7D4) & 0xFFFF]"),
    ("if ask('6C6B', table_word(w), k) & 0xFF:", "if ask('6C6B', table_word(w), k):"),
    ("cur = cur + 1 if cur < 0x50 else 1", "cur = cur + 1 if cur <= 0x50 else 1"),
    ("cur = cur + 1 if cur < 0x50 else 1", "cur = cur + 1 if cur < 0x50 else 0"),
    ("            if cur == start:\n                return 0", "            if cur == start:\n                return k"),
    ("ds[0xDD64], ds[0xDD65] = 0x0F, 0", "ds[0xDD64], ds[0xDD65] = 0x0E, 0"),
    ("ask('1EF4', table_word(wc), 0x19, 4)", "ask('1EF4', table_word(wc), 0x19, 5)"),
    ("b = reg['table'][cell + 0x18]", "b = reg['table'][cell + 0x19]"),
    ("calls.append(('0EE3', b, 0x19, (w6 + 4) & 0xFFFF))", "calls.append(('0EE3', b, 0x19, (w6 + 3) & 0xFFFF))"),
    ("        if msg == SPECIAL:", "        if msg != SPECIAL:"),
    ("v = (ask('0EA2', b) & 0xFF) + 0x80", "v = (ask('0EA2', b) & 0xFF) + 0x81"),
    ("v = (ask('0EA2', b) & 0xFF) + 0x80", "v = ask('0EA2', b) + 0x80"),
    ("u16(ds, TEAMS) + b * 0x3E - 0xE), 0x19, 0x13)", "u16(ds, TEAMS) + b * 0x3E - 0xD), 0x19, 0x13)"),
    ("u16(ds, TEAMS) + b * 0x3E - 0xE), 0x19, 0x13)", "u16(ds, TEAMS) + b * 0x3E - 0xE), 0x19, 0x12)"),
    ("calls.append(('0A12', (u16(ds, 0xDD5E), u16(ds, 0xDD5C)), (u16(ds, 0xDD5A), u16(ds, 0xDD58)), SCREEN))", "calls.append(('0A12', (u16(ds, 0xDD5E), u16(ds, 0xDD5C)), (u16(ds, 0xDD5E), u16(ds, 0xDD58)), SCREEN))"),
    ("        c3930(w4, 0x30, SPECIAL, w6)", "        c3930(w4, 0x31, SPECIAL, w6)"),
    ("        calls.append(('0D94', 2))", "        calls.append(('0D94', 3))"),
    ("        c3930(w4, 0x23, ('ds', 0x1468), w6)", "        c3930(w4, 0x24, ('ds', 0x1468), w6)"),
    ("        c3930(w4, 0x23, ('ds', 0x1468), w6)", "        c3930(w4, 0x23, ('ds', 0x1469), w6)"),
    ("if ds[KEY] in (0x4E, 0x6E, 0x59, 0x79):", "if ds[KEY] in (0x4E, 0x6E, 0x59, 0x7A):"),
    ("if ds[KEY] in (0x4E, 0x6E, 0x59, 0x79):", "if ds[KEY] in (0x4E, 0x6D, 0x59, 0x79):"),
    ("if ds[KEY] in (0x4E, 0x6E, 0x59, 0x79):", "if ds[KEY] in (0x4E, 0x6E, 0x59, 0x79, 0x1B):"),
    ("return int(ds[KEY] in (0x59, 0x79))", "return int(ds[KEY] in (0x4E, 0x6E))"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []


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
