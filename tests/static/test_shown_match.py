"""T385 (F380): the match engine's shown-match routine `0AB9:E1F2`: the listing, the tables, the rule against the
routines' machine code, the record."""
import importlib.util
import json
import random
import resource
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t385_check", ROOT / "runs/T385/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    cases = []
    for seed, count in check.FUZZ:
        rng = random.Random(seed)
        cases += [check.random_case(rng) for _ in range(count)]
    return cases + [named[1:] for named in check.NAMED] + check.boundary_cases()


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
    assert problems == [f'{key[0]}:{key[1]} in {name} changed']


def test_a_missing_routine_is_found():
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_03.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_03.asm']


@pytest.mark.parametrize('site', check.CITED, ids=lambda s: f'{s[0]}:{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('DS_SEG = 0x2864', 'DS_SEG = 0x2865'),
    ('0x0D91, 0xD0B8, 0xD0C4, 0xD0C6, 0x0D18)       # the bytes', '0x0D91, 0xD0B8, 0xD0C4, 0xD0C6, 0x0D19)       # the bytes'),
    ('CLUBS, COUNTS, SQUAD = 0xD6E4, 0xD6E0, 0xD198', 'CLUBS, COUNTS, SQUAD = 0xD6E5, 0xD6E0, 0xD198'),
    ('CLUBS, COUNTS, SQUAD = 0xD6E4, 0xD6E0, 0xD198', 'CLUBS, COUNTS, SQUAD = 0xD6E4, 0xD6E1, 0xD198'),
    ('CLUBS, COUNTS, SQUAD = 0xD6E4, 0xD6E0, 0xD198', 'CLUBS, COUNTS, SQUAD = 0xD6E4, 0xD6E0, 0xD199'),
    ('COPY = 0xFA0', 'COPY = 0xFA1'),
    ("    ask('00BA')\n", '    pass\n'),
    ('    entry = (club * 0xAE + week * 3 + 0xFF4F) & 0xFFFF', '    entry = (club * 0xAE + week * 3 + 0xFF50) & 0xFFFF'),
    ('    entry = (club * 0xAE + week * 3 + 0xFF4F) & 0xFFFF', '    entry = (club * 0xAD + week * 3 + 0xFF4F) & 0xFFFF'),
    ('    entry = (club * 0xAE + week * 3 + 0xFF4F) & 0xFFFF', '    entry = (club * 0xAE + week * 2 + 0xFF4F) & 0xFFFF'),
    ('    put16(ds, CLUBS + 2, club)\n    put16(ds, CLUBS, fixtures[(entry + 1) & 0xFFFF])', '    put16(ds, CLUBS, club)\n    put16(ds, CLUBS + 2, fixtures[(entry + 1) & 0xFFFF])'),
    ('fixtures[(entry + 1) & 0xFFFF])', 'fixtures[(entry + 2) & 0xFFFF])'),
    ('    venue = fixtures[(entry + 2) & 0xFFFF]', '    venue = fixtures[(entry + 1) & 0xFFFF]'),
    ('    ds[0x0D2A] = 1 if venue >> 4 == 1 else 0', '    ds[0x0D2A] = 1 if venue >> 4 == 2 else 0'),
    ('    ds[0x0D2A] = 1 if venue >> 4 == 1 else 0', '    ds[0x0D2A] = 1 if venue >> 4 else 0'),
    ('    ds[0x0D29] = 1 if venue & 0xF == 1 else 0', '    ds[0x0D29] = 1 if venue & 0xF == 2 else 0'),
    ('    ds[0x0D29] = 1 if venue & 0xF == 1 else 0', '    ds[0x0D29] = 1 if venue & 0xF else 0'),
    ("    ask('19CA')\n", '    pass\n'),
    ('    put16(ds, 0xD0C4, 0)\n', '    pass\n'),
    ('    put16(ds, 0xD0C6, 0xFFFF)', '    put16(ds, 0xD0C6, 0xFFFE)'),
    ("    ask('88DA')\n", '    pass\n'),
    ("    ask('026C', 0x37, 0x28, 0xD148, DS_SEG)", "    ask('026C', 0x37, 0x28, 0xD149, DS_SEG)"),
    ("    ask('026C', 0x37, 0x28, 0xD148, DS_SEG)", "    ask('026C', 0x38, 0x28, 0xD148, DS_SEG)"),
    ('    ds[SQUAD:SQUAD + 0x28] = bytes(0x28)', '    ds[SQUAD:SQUAD + 0x27] = bytes(0x27)'),
    ('    ds[SQUAD:SQUAD + 0x28] = bytes(0x28)', '    pass'),
    ("        if not ask('0E7A', owner) & 0xFF:", "        if ask('0E7A', owner) & 0xFF:"),
    ("        if not ask('0E7A', owner) & 0xFF:", "        if not ask('0E7A', owner):"),
    ('        owner = u16(ds, CLUBS + 2 * side)\n', '        owner = u16(ds, CLUBS + 2 * (1 - side))\n'),
    ("            ask('9CAC', owner)\n", '            pass\n'),
    ("            ask('9EF3', owner)\n", "            ask('9EF3', side)\n"),
    ("            ask('A23C', side)", "            ask('A23C', owner & 0xFF)"),
    ('    put16(ds, 0xD142, 0)\n', '    pass\n'),
    ('    put16(ds, 0xD0CC, 0)\n', '    pass\n'),
    ('    put16(ds, 0xD0CE, 0)\n', '    pass\n'),
    ("    ask('86E9')\n", '    pass\n'),
    ("    ask('284E')\n", '    pass\n'),
    ("    ask('DA41')\n", '    pass\n'),
    ('    ds[0x0D91] = 1\n', '    pass\n'),
    ('    ds[0xCF5E:0xCF5E + 0x14] = bytes(0x14)', '    ds[0xCF5E:0xCF5E + 0x13] = bytes(0x13)'),
    ('    ds[0xD1CC] = 0\n', '    pass\n'),
    ('    ds[0xD074] = 0\n', '    pass\n'),
    ('    ds[0xD075] = 0\n', '    pass\n'),
    ("    ask('D5D6', 1)", "    ask('D5D6', 0)"),
    ('    drawn[:COPY] = background[:COPY]', '    background[:COPY] = drawn[:COPY]'),
    ('        first = (u16(ds, CLUBS + 2 * side) * 0x3E - 0x3E) & 0xFFFF', '        first = (u16(ds, CLUBS + 2 * side) * 0x3E) & 0xFFFF'),
    ('        for place in range(1, 21):', '        for place in range(1, 20):'),
    ('            if word != 0:', '            if word != 1:'),
    ('(0xD197 + side * 0x14 + place)', '(0xD197 + side * 0x13 + place)'),
    ('(0xD197 + side * 0x14 + place)', '(0xD198 + side * 0x14 + place)'),
    ('players[(word * 0xF + 6) & 0xFFFF]', 'players[(word * 0xF + 5) & 0xFFFF]'),
    ('players[(word * 0xF + 6) & 0xFFFF]', 'players[(word * 0xE + 6) & 0xFFFF]'),
    ('        last = ds[COUNTS + side] + 11', '        last = ds[COUNTS + side] + 10'),
    ('        for place in range(12, last + 1):', '        for place in range(11, last + 1):'),
    ('        for place in range(12, last + 1):', '        for place in range(12, last):'),
    ('u16(rows, first + 2 * place - 2)) & 0xFF:', 'u16(rows, first + 2 * place)) & 0xFF:'),
    ('u16(rows, first + 2 * place - 2)) & 0xFF:', 'u16(rows, first + 2 * place - 2)):'),
    ('                ds[COUNTS + side] -= 1', '                ds[COUNTS + side] -= 2'),
    ('    if table[0xF2] == 0:', '    if table[0xF2] != 0:'),
    ('        ds[0xD0B8] = 1\n', '        pass\n'),
    ("        ask('DB68')\n", '        pass\n'),
    ("    ask('E008', 'link')", "    ask('E008', 0)"),
    ("    ask('045C', 0, 1 if ds[0xD084] != club else 0)", "    ask('045C', 0, 1 if ds[0xD084] == club else 0)"),
    ("    ask('045C', 0, 1 if ds[0xD084] != club else 0)", "    ask('045C', 1, 1 if ds[0xD084] != club else 0)"),
    ("    ask('045C', 0, 1 if ds[0xD084] != club else 0)", "    ask('045C', 0, 1 if ds[0xD084] != fixtures[(entry + 1) & 0xFFFF] else 0)"),
    ("    ask('B570')\n", '    pass\n'),
    ("    ask('0C7A')\n", '    pass\n'),
    ('    ds[0x0D18] = 0\n', '    pass\n'),
    ("    ds[0x0D91] = 0\n    ask('00CD')", "    ask('00CD')"),
    ("    ask('00CD')\n", '    pass\n'),
]


def _mutant_cap(old_limit):
    """The address-space cap for one mutant: 6 GiB above what the process already maps (the tests before it in a CI chunk can leave it large), never above the limits already set."""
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
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (_mutant_cap(old_limit), old_limit[1]))      # a wrong reading may never end the loop: the model grows without bound and fails with MemoryError
    try:
        found = check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []
    except MemoryError:                     # a runaway mutant: the rule is found wrong (the real rule stays far below the cap)
        found = True
    finally:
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
