"""T273 (F268): the match engine's roster and record routines `0AB9:A5BE`, `A613`, `A741`, `A7BB`, `AC52`, `B52C`, `C358`, `C4B3`, `E4CA`, `E532`, `0060`, `0020` and `1998:0085`, `0273`: the listing, the tables,
the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t273_check", ROOT / "runs/T273/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng, name) for name in check.NAMES for _ in range(25)] + [n[1:4] for n in check.NAMED] + check.boundary_cases()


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


def test_the_tables_hold():
    assert check.table_problems() == []


def test_a_changed_table_is_found():
    assert len(check.table_problems(raw=bytes([4, 2, 5, 6, 7, 8, 0, 1, 0, 0, 0, 0]))) == 1
    assert check.table_problems(raw=bytes(12) + check.tables()[12:]) != []
    assert check.table_problems(model=mutated_model("REPLACE_TABLES = (0xC67, 0xC6D)", "REPLACE_TABLES = (0xC67, 0xC6E)")) != []
    assert check.table_problems(model=mutated_model("FILL_TABLE, LAYOUT_TABLE = 0x95A, 0x8DC", "FILL_TABLE, LAYOUT_TABLE = 0x95A, 0x8DD")) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


def test_the_named_claims_set_the_state_they_name():
    """Each named call reads the bytes its text names (the lesson of T280): the data segment's keys are whole hex addresses."""
    for claim, routine, args, spec in check.NAMED:
        for key in spec['ds']:
            assert 0 <= key < 0x10000, claim
    assert check.build_state(check.call('C4B3', (1, 2), ds={0xDE88: 9})[2])['ds'][0xDE88] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("SLOTS = 11", "SLOTS = 10"),
    ("ROLE_ROW, ROLE_BYTE = 8, 6", "ROLE_ROW, ROLE_BYTE = 8, 7"),
    ("for i in range(2, SLOTS + 1):\n            pid = ident(i)\n            if ok(pid):", "for i in range(1, SLOTS + 1):\n            pid = ident(i)\n            if ok(pid):"),
    ("                reg['rows'][row(pid)] = 0\n                return", "                reg['rows'][row(pid)] = 1\n                return"),
    ("                reg['rows'][row(pid)] = 0\n                return", "                reg['rows'][row(pid)] = 0"),
    ("for j in range(2 if w == 2 else 1, 6):", "for j in range(1, 6):"),
    ("for j in range(2 if w == 2 else 1, 6):", "for j in range(2 if w == 2 else 0, 6):"),
    ("for j in range(2 if w == 2 else 1, 6):", "for j in range(2 if w & 0xFF == 2 else 1, 6):"),
    ("if counts.get(r, 0) > ds[REPLACE_TABLES[1] + j]:", "if counts.get(r, 0) >= ds[REPLACE_TABLES[1] + j]:"),
    ("                if role(pid) == chosen and ok(pid):", "                if ok(pid) and role(pid) == chosen:"),
    ("                    reg['rows'][row(pid)] = w & 0xFF\n                    break", "                    reg['rows'][row(pid)] = w & 0xFF"),
    ("            if ok(pid) and 3 <= role(pid) <= 4:", "            if ok(pid) and 3 <= role(pid) <= 5:"),
    ("            if ok(pid) and 3 <= role(pid) <= 4:", "            if ok(pid) and 3 < role(pid) <= 4:"),
    ("                reg['rows'][row(pid)] = 2", "                reg['rows'][row(pid)] = 3"),
    ("            if 9 <= role(pid) <= 0xB and ok(pid):", "            if 9 <= role(pid) <= 0xC and ok(pid):"),
    ("            if 9 <= role(pid) <= 0xB and ok(pid):", "            if 8 <= role(pid) <= 0xB and ok(pid):"),
    ("                reg['rows'][row(pid)] = 0xD\n                return", "                reg['rows'][row(pid)] = 0xC\n                return"),
    ("        if reg['rows'][base + 1] > 0x11:", "        if reg['rows'][base + 1] >= 0x11:"),
    ("            reg['rows'][base + 6] = reg['rows'][base + 7]", "            reg['rows'][base + 6] = reg['rows'][base + 1]"),
    ("        if ds[0xD91]:", "        if ds[0xD92]:"),
    ("def b52c(w):\n        found = 1", "def b52c(w):\n        found = 0"),
    ("s8(frame[FL - 1]) * 0x21", "frame[FL - 1] * 0x21"),
    ("s8(frame[FL - 1]) * 0x21", "s8(frame[FL - 1]) * 0x22"),
    ("if u16(ds, (s8(frame[FL - 1]) * 0x21 + 3 * k + 0xD0E3) & 0xFFFF) == w & 0xFFFF:", "if u16(ds, (s8(frame[FL - 1]) * 0x21 + 3 * k + 0xD0E3) & 0xFFFF) == w & 0xFF:"),
    ("        if reg['rows'][(u16(ds, PTR['rows']) + 8 * p + 1) & 0xFFFF] < 0x12:", "        if reg['rows'][(u16(ds, PTR['rows']) + 8 * p + 1) & 0xFFFF] <= 0x12:"),
    ("        if n & 0xFF:\n            calls.append(('0702', MESSAGE))\n            return", "        if n:\n            calls.append(('0702', MESSAGE))\n            return"),
    ("        if reg['rows15'][r15 + 0xC]:\n            reg['rows15'][r15 + 0xD] = 0", "        if reg['rows15'][r15 + 0xD]:\n            reg['rows15'][r15 + 0xD] = 0"),
    ("calls.append(('C0A3', p, 0, 0))", "calls.append(('C0A3', p, 0, 1))"),
    ("reg['table'][u16(ds, PTR['table']) + 4]", "reg['table'][u16(ds, PTR['table']) + 5]"),
    ("        ds[0xCD4] = first & 0xFF", "        ds[0xCD4] = second & 0xFF"),
    ("        ds[0xDE8A] = ds[0xDE88]\n        ds[0xDE88] = 2", "        ds[0xDE8A] = ds[0xDE88]\n        ds[0xDE88] = 3"),
    ("(ds[SCORE[0]] + 16 * ds[SCORE[1]]) & 0xFF", "(ds[SCORE[0]] + 8 * ds[SCORE[1]]) & 0xFF"),
    ("(ds[SCORE[0]] + 16 * ds[SCORE[1]]) & 0xFF", "(ds[SCORE[1]] + 16 * ds[SCORE[0]]) & 0xFF"),
    ("(j * 0xAE & 0xFFFF) + 3 * k - 0xB0)", "(j * 0xAE & 0xFFFF) + 3 * k - 0xB1)"),
    ("u16(ds, PTR['teams']) + b * 0x3E - 7", "u16(ds, PTR['teams']) + b * 0x3E - 6"),
    ("        if ds[0xD6DD] == 0:", "        if ds[0xD6DE] == 0:"),
    ("a = s8(ds[SCORE[0]] - ds[SCORE[1]])", "a = s8(ds[SCORE[1]] - ds[SCORE[0]])"),
    ("cb = (u16(ds, PTR['club']) + 0x2E * w) & 0xFFFF", "cb = (u16(ds, PTR['club']) + 0x2F * w) & 0xFFFF"),
    ("        if a > s8((x & 15) - (x >> 4)) and a > 0:", "        if a >= s8((x & 15) - (x >> 4)) and a > 0:"),
    ("        if a > s8((x & 15) - (x >> 4)) and a > 0:", "        if a > s8((x & 15) - (x >> 4)) and a >= 0:"),
    ("        if a > s8((x & 15) - (x >> 4)) and a > 0:", "        if a > s8((x >> 4) - (x & 15)) and a > 0:"),
    ("        if a < s8((x & 15) - (x >> 4)) and a < 0:", "        if a <= s8((x & 15) - (x >> 4)) and a < 0:"),
    ("        if a < s8((x & 15) - (x >> 4)) and a < 0:", "        if a < s8((x & 15) - (x >> 4)) and a <= 0:"),
    ("        x = reg['club'][(cb - 0x14) & 0xFFFF]", "        x = reg['club'][(cb - 0x15) & 0xFFFF]"),
    ("            e4ca((cb - 0x1A) & 0xFFFF, w)", "            e4ca((cb - 0x19) & 0xFFFF, w)"),
    ("            e4ca((cb - 0x16) & 0xFFFF, w)", "            e4ca((cb - 0x17) & 0xFFFF, w)"),
    ("put(base + 2 * x - 2, attr + 0xDC)", "put(base + 2 * x - 2, attr + 0xDD)"),
    ("put(base + 2 * ((x + 0x50) & 0xFFFF) - 2, attr + 0xDB)", "put(base + 2 * ((x + 0x51) & 0xFFFF) - 2, attr + 0xDB)"),
    ("put(base + 2 * ((x + 0x50) & 0xFFFF) - 2, attr + 0xDB)", "put(base + 2 * ((x + 0x50) & 0xFFFF) - 2, attr + 0xDA)"),
    ("                if i < 4:", "                if i < 5:"),
    ("                if i < 4:", "                if i <= 3 and i != 2:"),
    ("                    for n in range(4):", "                    for n in range(3):"),
    ("put(at + 2 * n, fw(frame, 4) + 0xDF)", "put(at + 2 * n, fw(frame, 4) + 0xDE)"),
    ("                    at = fw(frame, -0xA) + 2 * ((w + t + 1) & 0xFFFF) - 2", "                    at = fw(frame, -0xA) + 2 * ((w + t) & 0xFFFF) - 2"),
    ("for i in range(1, 8):\n            if ds[(LAYOUT_TABLE", "for i in range(1, 7):\n            if ds[(LAYOUT_TABLE"),
    ("calls.append(('007C', 0x1C, ('ds', 0xD1D0)))", "calls.append(('007C', 0x1B, ('ds', 0xD1D0)))"),
    ("        if b == 6 and w6 in (0xC, 0x16):", "        if b == 6 and w6 in (0xC, 0x16, 0x21):"),
    ("        return int(b in (7, 8) and w6 in (0xC, 0x16, 0x21, 0x2B, 0x35))", "        return int(b in (7, 8, 9) and w6 in (0xC, 0x16, 0x21, 0x2B, 0x35))"),
    ("        return int(b in (7, 8) and w6 in (0xC, 0x16, 0x21, 0x2B, 0x35))", "        return int(b in (7, 8) and w6 in (0xC, 0x16, 0x21, 0x2B, 0x36))"),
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
