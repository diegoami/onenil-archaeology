"""T373 (F368): the match engine's match-phase set-up and turn loop `0AB9:8434`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t373_check", ROOT / "runs/T373/check.py")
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
    ('CS_SEG, MESSAGE = 0x0AB9, 0x8422', 'CS_SEG, MESSAGE = 0x0AB9, 0x8423'),
    ('CS_SEG, MESSAGE = 0x0AB9, 0x8422', 'CS_SEG, MESSAGE = 0x0ABA, 0x8422'),
    ('CLOCK, CLOCK_LIMIT, CLOCK_MIN = 2, 0x1E, 2', 'CLOCK, CLOCK_LIMIT, CLOCK_MIN = 1, 0x1E, 2'),
    ('CLOCK, CLOCK_LIMIT, CLOCK_MIN = 2, 0x1E, 2', 'CLOCK, CLOCK_LIMIT, CLOCK_MIN = 2, 0x1F, 2'),
    ('CLOCK, CLOCK_LIMIT, CLOCK_MIN = 2, 0x1E, 2', 'CLOCK, CLOCK_LIMIT, CLOCK_MIN = 2, 0x1E, 3'),
    ('SCREEN, SKIP = 0xD1CB, 0x3D', 'SCREEN, SKIP = 0xD1CC, 0x3D'),
    ('SCREEN, SKIP = 0xD1CB, 0x3D', 'SCREEN, SKIP = 0xD1CB, 0x3E'),
    ('FROZEN, SAVED = 0xD074, 0xD075', 'FROZEN, SAVED = 0xD075, 0xD075'),
    ('FROZEN, SAVED = 0xD074, 0xD075', 'FROZEN, SAVED = 0xD074, 0xD074'),
    ('COUNTERS = 0xD0C4', 'COUNTERS = 0xD0C5'),
    ('CLUBS = 0xD6E4', 'CLUBS = 0xD6E5'),
    ('FIRST_TURN = 0xD0AD', 'FIRST_TURN = 0xD0AE'),
    ('GIVEN = 5', 'GIVEN = 4'),
    ('COPY = 0xFA0', 'COPY = 0xFA1'),
    ('COPY = 0xFA0', 'COPY = 0xF9F'),
    ("    saved = table2[CLOCK]\n    if table2[CLOCK] < CLOCK_LIMIT:", "    saved = table2[CLOCK]\n    if table2[CLOCK] <= CLOCK_LIMIT:"),
    ("        table2[CLOCK] += 1", "        table2[CLOCK] += 2"),
    ("    table2[CLOCK] = max(table2[CLOCK], CLOCK_MIN)", "    table2[CLOCK] = min(table2[CLOCK], CLOCK_MIN)"),
    ("    ask('1C7E', 0, table2[CLOCK], ds[FROZEN])", "    ask('1C7E', 1, table2[CLOCK], ds[FROZEN])"),
    ("    if ds[SCREEN]:", "    if not ds[SCREEN]:"),
    ("    ds[FROZEN] = 0\n    ds[COUNTERS] = ds[COUNTERS + 1] = 0", "    ds[COUNTERS] = ds[COUNTERS + 1] = 0"),
    ("    ds[COUNTERS] = ds[COUNTERS + 1] = 0\n    turns", "    ds[COUNTERS] = 0\n    turns"),
    ("    ds[COUNTERS] = ds[COUNTERS + 1] = 0\n    turns", "    ds[COUNTERS + 1] = 0\n    turns"),
    ("        ask('7EF0' if ask('0E7A', u16(ds, CLUBS + 2 * side), table2[CLOCK], ds[FROZEN]) & 0xFF else '8256', 'link')", "        ask('8256' if ask('0E7A', u16(ds, CLUBS + 2 * side), table2[CLOCK], ds[FROZEN]) & 0xFF else '7EF0', 'link')"),
    ("        ask('7EF0' if ask('0E7A', u16(ds, CLUBS + 2 * side), table2[CLOCK], ds[FROZEN]) & 0xFF else '8256', 'link')", "        ask('7EF0' if ask('0E7A', u16(ds, CLUBS + 2 * side), table2[CLOCK], ds[FROZEN]) else '8256', 'link')"),
    ("    map_a[:COPY] = map_b[:COPY]", "    map_b[:COPY] = map_a[:COPY]") if False else ("    map_a[:COPY] = map_b[:COPY]", "    map_a[1:COPY] = map_b[1:COPY]"),
    ("    while ds[COUNTERS + 1] + turns[1] >= ds[COUNTERS] and ds[COUNTERS] + turns[0] >= ds[COUNTERS + 1]:", "    while ds[COUNTERS + 1] + turns[1] > ds[COUNTERS] and ds[COUNTERS] + turns[0] >= ds[COUNTERS + 1]:"),
    ("    while ds[COUNTERS + 1] + turns[1] >= ds[COUNTERS] and ds[COUNTERS] + turns[0] >= ds[COUNTERS + 1]:", "    while ds[COUNTERS + 1] + turns[1] >= ds[COUNTERS] and ds[COUNTERS] + turns[0] > ds[COUNTERS + 1]:"),
    ("    while ds[COUNTERS + 1] + turns[1] >= ds[COUNTERS] and ds[COUNTERS] + turns[0] >= ds[COUNTERS + 1]:", "    while ds[COUNTERS + 1] + turns[1] >= ds[COUNTERS] or ds[COUNTERS] + turns[0] >= ds[COUNTERS + 1]:"),
    ("    while ds[COUNTERS + 1] + turns[1] >= ds[COUNTERS] and ds[COUNTERS] + turns[0] >= ds[COUNTERS + 1]:", "    while ds[COUNTERS + 1] + turns[0] >= ds[COUNTERS] and ds[COUNTERS] + turns[1] >= ds[COUNTERS + 1]:"),
    ("        ds[COUNTERS], ds[COUNTERS + 1] = answer & 0xFF, (answer >> 8) & 0xFF", "        ds[COUNTERS], ds[COUNTERS + 1] = (answer >> 8) & 0xFF, answer & 0xFF"),
    ("        if turns[side] > 0:", "        if turns[side] > 1:"),
    ("        side = 1 if side == 0 else 0", "        side = side"),
    ("    table2[CLOCK] = saved", "    table2[CLOCK] = saved + 1"),
    ("    ds[FROZEN] = ds[SAVED]", "    ds[FROZEN] = 0"),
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
