"""T457 (F452): four match-area routines (`1B55:4759`, `1998:186C`, `1B55:24C3`, `1B55:500B`): the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t457_check", ROOT / "runs/T457/check.py")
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
    ('SIDES, SLOT_WORD, OWN = 0xD6DE, 0xD6E0, 0xD6DD', 'SIDES, SLOT_WORD, OWN = 0xD6DF, 0xD6E0, 0xD6DD'),
    ('SIDES, SLOT_WORD, OWN = 0xD6DE, 0xD6E0, 0xD6DD', 'SIDES, SLOT_WORD, OWN = 0xD6DE, 0xD6E1, 0xD6DD'),
    ('SIDES, SLOT_WORD, OWN = 0xD6DE, 0xD6E0, 0xD6DD', 'SIDES, SLOT_WORD, OWN = 0xD6DE, 0xD6E0, 0xD6DC'),
    ('GROUP = 0xDCA5', 'GROUP = 0xDCA6'),
    ('ROLES, ROLE_ROW = 0xD9A, 0xDA6', 'ROLES, ROLE_ROW = 0xD9B, 0xDA6'),
    ('ROLES, ROLE_ROW = 0xD9A, 0xDA6', 'ROLES, ROLE_ROW = 0xD9A, 0xDA7'),
    ('        side = signed_byte(args[0])\n        answer = (ds[(SLOT_WORD + side) & 0xFFFF] + ds[OWN] - ds[(SIDES + side) & 0xFFFF]) & 0xFFFF', '        side = args[0] & 0xFF\n        answer = (ds[(SLOT_WORD + side) & 0xFFFF] + ds[OWN] - ds[(SIDES + side) & 0xFFFF]) & 0xFFFF'),
    ('ds[(SLOT_WORD + side) & 0xFFFF] + ds[OWN] - ds[(SIDES + side) & 0xFFFF]) & 0xFFFF', 'ds[(SLOT_WORD + side) & 0xFFFF] + ds[OWN] - ds[(SIDES + side) & 0xFFFF]) & 0xFF'),
    ('ds[(SLOT_WORD + side) & 0xFFFF] + ds[OWN] - ds[(SIDES + side) & 0xFFFF]) & 0xFFFF', 'ds[(SLOT_WORD + side) & 0xFFFF] - ds[OWN] - ds[(SIDES + side) & 0xFFFF]) & 0xFFFF'),
    ('ds[(SLOT_WORD + side) & 0xFFFF] + ds[OWN] - ds[(SIDES + side) & 0xFFFF]) & 0xFFFF', 'ds[(SLOT_WORD + side) & 0xFFFF] + ds[OWN] + ds[(SIDES + side) & 0xFFFF]) & 0xFFFF'),
    ('        at = (args[0] * 15) & 0xFFFF', '        at = (args[0] * 14) & 0xFFFF'),
    ('        if ds[OWN]:\n            players[(at + 4) & 0xFFFF]', '        if not ds[OWN]:\n            players[(at + 4) & 0xFFFF]'),
    ('players[(at + 4) & 0xFFFF] = (players[(at + 4) & 0xFFFF] + 1) & 0xFF', 'players[(at + 4) & 0xFFFF] = (players[(at + 4) & 0xFFFF] + 2) & 0xFF'),
    ('players[(at + 4) & 0xFFFF] = (players[(at + 4) & 0xFFFF] + 1) & 0xFF', 'players[(at + 3) & 0xFFFF] = (players[(at + 3) & 0xFFFF] + 1) & 0xFF'),
    ('            put16(players, at, u16(players, at) + 1)', '            put16(players, at, u16(players, at) + 2)'),
    ('            put16(players, at, u16(players, at) + 1)', '            players[at & 0xFFFF] = (players[at & 0xFFFF] + 1) & 0xFF'),
    ('        club, week = args\n', '        week, club = args\n'),
    ("stored = regions['results'][(club * 0x3A + week - 0x3B) & 0xFFFF]", "stored = regions['results'][(club * 0x3A + week - 0x3A) & 0xFFFF]"),
    ('low, high = stored & 0xF, stored >> 4', 'low, high = stored >> 4, stored & 0xF'),
    ("opponent = regions['calendar'][(club * 0xAE + week * 3 - 0xB0) & 0xFFFF]", "opponent = regions['calendar'][(club * 0xAE + week * 3 - 0xB1) & 0xFFFF]"),
    ('        inc(home, 0)\n        inc(away, 0)', '        inc(home, 0)'),
    ('        add_word(home, 8, low)\n        add_word(away, 10, low)\n        add_word(home, 10, high)\n        add_word(away, 8, high)', '        add_word(home, 8, low)\n        add_word(away, 10, low)\n        add_word(home, 10, high)\n        add_word(away, 8, low)'),
    ('        add_word(home, 8, low)\n        add_word(away, 10, low)', '        add_word(home, 8, low)\n        add_word(away, 8, low)'),
    ('        if low > high:\n            inc(home, 2)', '        if low >= high:\n            inc(home, 2)'),
    ('            inc(home, 2)\n            inc(home, 1, 2)\n            inc(away, 7)', '            inc(home, 2)\n            inc(home, 1, 3)\n            inc(away, 7)'),
    ('            inc(home, 2)\n            inc(home, 1, 2)\n            inc(away, 7)', '            inc(home, 2)\n            inc(home, 1, 2)\n            inc(away, 6)'),
    ('            inc(home, 4)\n            inc(home, 1)\n            inc(away, 5)\n            inc(away, 1)', '            inc(home, 4)\n            inc(home, 1)\n            inc(away, 4)\n            inc(away, 1)'),
    ('            inc(home, 4)\n            inc(home, 1)\n            inc(away, 5)\n            inc(away, 1)', '            inc(home, 4)\n            inc(home, 1)\n            inc(away, 5)'),
    ('            inc(home, 6)\n            inc(away, 3)\n            inc(away, 1, 2)', '            inc(home, 6)\n            inc(away, 3)\n            inc(away, 1)'),
    ('            inc(home, 6)\n            inc(away, 3)\n            inc(away, 1, 2)', '            inc(home, 5)\n            inc(away, 3)\n            inc(away, 1, 2)'),
    ('            return (row * 12 - 12 + k) & 0xFFFF', '            return (row * 12 - 11 + k) & 0xFFFF'),
    ('        seg, off, last, role = args\n', '        seg, off, role, last = args\n'),
    ('        for j in range(12, last + 1):', '        for j in range(11, last + 1):'),
    ('        for j in range(12, last + 1):', '        for j in range(12, last):'),
    ('            player = u16(row, off + 2 * j - 2)', '            player = u16(row, off + 2 * j)'),
    ("            if ask('4F89', player):\n                continue", "            if not ask('4F89', player):\n                continue"),
    ('records[(player * 8 + 7) & 0xFFFF]', 'records[(player * 8 + 6) & 0xFFFF]'),
    ('ds[(ROLE_ROW + role * 14 + records[', 'ds[(ROLE_ROW + role * 13 + records['),
    ("            if pos > 0:\n                if (1 if pos > 3 else 0) != ask('4E81', player):", "            if pos >= 0:\n                if (1 if pos > 3 else 0) != ask('4E81', player):"),
    ("if (1 if pos > 3 else 0) != ask('4E81', player):", "if (1 if pos > 3 else 0) == ask('4E81', player):"),
    ("if (1 if pos > 3 else 0) != ask('4E81', player):", "if (1 if pos >= 3 else 0) != ask('4E81', player):"),
    ("if (1 if pos > 3 else 0) != ask('4E81', player):", "if (1 if pos > 4 else 0) != ask('4E81', player):"),
    ('                    value >>= 1', '                    value >>= 2'),
    ('            if value > bestval:', '            if value >= bestval:'),
    ('        pos = text.find(sub) + 1', '        pos = text.rfind(sub) + 1'),
    ('        pos = text.find(sub) + 1', '        pos = text.find(sub)'),
    ('        sub = bytes([role & 0xFF])', '        sub = bytes([role & 0x7F])'),
    ('        answer = best\n', '        answer = bestval\n'),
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


def test_the_record_lists_only_the_bytes_a_routine_changed():
    """`4759` and `500B` write no region; `186C` counts in the player records, `24C3` in the group table (r0001 listed the padding too)."""
    regions = {}
    for case in RECORD['cases']:
        regions.setdefault(case['routine'], set()).update(case['regions_changed'])
    assert regions == {'4759': set(), '186C': {'players'}, '24C3': {'table'}, '500B': set()}
