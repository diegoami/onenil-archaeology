"""T336 (F331): the manager's squad set-up `1B55:68EB`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import resource
import signal
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t336_check", ROOT / "runs/T336/check.py")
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
    assert check.build_state(check.call('68EB', (1,), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('GAME, TEAMS, PLAYERS, EXTRA = 0xD7D2, 0xD7C2, 0xD7BA, 0xD7BE', 'GAME, TEAMS, PLAYERS, EXTRA = 0xD7C2, 0xD7D2, 0xD7BA, 0xD7BE'),
    ('GAME, TEAMS, PLAYERS, EXTRA = 0xD7D2, 0xD7C2, 0xD7BA, 0xD7BE', 'GAME, TEAMS, PLAYERS, EXTRA = 0xD7D2, 0xD7C2, 0xD7BE, 0xD7BA'),
    ('MANAGER_CLUB = 0xDCB9', 'MANAGER_CLUB = 0xDCBA'),
    ('(club * 0x3E & 0xFFFF) - 0x3E', '(club * 0x3E & 0xFFFF)'),
    ('level = ds[(0xD885 + club) & 0xFFFF]', 'level = ds[(0xD886 + club) & 0xFFFF]'),
    ("def tw(i):\n        return u16(reg['teams'], team + 2 * i - 2)", "def tw(i):\n        return u16(reg['teams'], team + 2 * i)"),
    ('(m * 0x28 & 0xFFFF)', '(m * 0x29 & 0xFFFF)'),
    ("u16(reg['table'], game + 0x2E + 2 * i)", "u16(reg['table'], game + 0x2C + 2 * i)"),
    ("reg['teams'][(team + 0x39) & 0xFFFF] = ds[(0x93F7 + level) & 0xFFFF]", "reg['teams'][(team + 0x38) & 0xFFFF] = ds[(0x93F7 + level) & 0xFFFF]"),
    ('ds[(0x93F7 + level) & 0xFFFF]', 'ds[(0x93F8 + level) & 0xFFFF]'),
    ("    calls.append(('1B55:6835', SEG['table'], (game + 0x30) & 0xFFFF, BP))\n    calls.append(('1B55:6835', SEG['teams'], team, BP))", "    calls.append(('1B55:6835', SEG['teams'], team, BP))\n    calls.append(('1B55:6835', SEG['table'], (game + 0x30) & 0xFFFF, BP))"),
    ('(game + 0x30) & 0xFFFF, BP))\n    calls.append', '(game + 0x2E) & 0xFFFF, BP))\n    calls.append'),
    ('    for i in range(1, 0x15):                                                     # the staff words move', '    for i in range(1, 0x14):                                                     # the staff words move'),
    ("            if answer('1B55:5CA9') & 0xFFFF:\n", "            if answer('1B55:5CA9') & 0xFF:\n"),
    ("            if answer('1B55:5CA9') & 0xFFFF:\n", "            if not answer('1B55:5CA9') & 0xFFFF:\n"),
    ("                put_tw(answer('1B55:5CA9') & 0xFFFF, word)", "                put_tw(answer('1B55:5CA9') & 0xFF, word)"),
    ("                put_tw(answer('1B55:5CA9') & 0xFFFF, word)", "                put_tw(word, answer('1B55:5CA9') & 0xFFFF)"),
    ("reg['table'][(game + 0x2E + 2 * i) & 0xFFFF] = reg['table'][(game + 0x2F + 2 * i) & 0xFFFF] = 0", "reg['table'][(game + 0x2E + 2 * i) & 0xFFFF] = 0"),
    ("reg['table'][(game + 0x2E + 2 * i) & 0xFFFF] = reg['table'][(game + 0x2F + 2 * i) & 0xFFFF] = 0", "reg['table'][(game + 0x2F + 2 * i) & 0xFFFF] = 0"),
    ("calls.append(('1B55:67E6', SEG['table'], (game + 0x30) & 0xFFFF, i, BP))", "calls.append(('1B55:67E6', SEG['table'], (game + 0x30) & 0xFFFF, i + 1, BP))"),
    ('    for i in range(1, 0xE):                                                      # empty', '    for i in range(1, 0xD):                                                      # empty'),
    ('    for i in range(1, 0xE):                                                      # empty', '    for i in range(0, 0xE):                                                      # empty'),
    ("calls.append(('1B55:680B', i, ds[(0x9404 + 0xE * level + i) & 0xFFFF], BP))", "calls.append(('1B55:680B', i, ds[(0x9404 + 0xD * level + i) & 0xFFFF], BP))"),
    ("calls.append(('1B55:680B', i, ds[(0x9404 + 0xE * level + i) & 0xFFFF], BP))", "calls.append(('1B55:680B', i, ds[(0x9405 + 0xE * level + i) & 0xFFFF], BP))"),
    ('    limit = ds[(0xA262 + ', '    limit = ds[(0xA263 + '),
    ('    for i in range(0xE, limit + 1):', '    for i in range(0xE, limit):'),
    ('    for i in range(0xE, limit + 1):', '    for i in range(0xD, limit + 1):'),
    ('ds[(0x9404 + 0xE * level + ds[(0xD84 + i) & 0xFFFF]) & 0xFFFF]', 'ds[(0x9404 + 0xE * level + ds[(0xD85 + i) & 0xFFFF]) & 0xFFFF]'),
    ('ds[(0x9404 + 0xE * level + ds[(0xD84 + i) & 0xFFFF]) & 0xFFFF]', 'ds[(0x9404 + 0xE * level + i) & 0xFFFF]'),
    ("    count = reg['teams'][(team + 0x32) & 0xFFFF]", "    count = reg['teams'][(team + 0x33) & 0xFFFF]"),
    ("    for i in range(1, count + 1):                                                # every player's key", "    for i in range(1, count):                                                # every player's key"),
    ("reg['players'][(record + 6) & 0xFFFF] = reg['players'][(record + 7) & 0xFFFF]", "reg['players'][(record + 7) & 0xFFFF] = reg['players'][(record + 6) & 0xFFFF]"),
    ("calls.append(('1B55:7777', SEG['teams'], team, club))", "calls.append(('1B55:7777', SEG['teams'], team, m))"),
    ("    if reg['players'][(player(tw(1)) + 7) & 0xFFFF]:", "    if reg['players'][(player(tw(1)) + 6) & 0xFFFF]:"),
    ("calls.append(('1B55:680B', count + 1, 0, BP))", "calls.append(('1B55:680B', count, 0, BP))"),
    ('a, b = (team + 2 * count - 2) & 0xFFFF, team\n', 'a, b = (team + 2 * count) & 0xFFFF, team\n'),
    ('        if i < 0xC:\n', '        if i <= 0xC:\n'),
    ('        if i < 0xC:\n', '        if i < 0xB:\n'),
    ("reg['extra'][(other + 0xA) & 0xFFFF] = 0\n", "reg['extra'][(other + 0xB) & 0xFFFF] = 0\n"),
    ("        if reg['extra'][(other + 0xC) & 0xFFFF] > 0 and reg['extra'][(other + 0xD) & 0xFFFF] == 2:", "        if reg['extra'][(other + 0xC) & 0xFFFF] > 0 and reg['extra'][(other + 0xD) & 0xFFFF] == 1:"),
    ("        if reg['extra'][(other + 0xC) & 0xFFFF] > 0 and reg['extra'][(other + 0xD) & 0xFFFF] == 2:", "        if reg['extra'][(other + 0xC) & 0xFFFF] >= 0 and reg['extra'][(other + 0xD) & 0xFFFF] == 2:"),
    ("        elif reg['extra'][(other + 0xC) & 0xFFFF] == 0 and reg['players'][(record + 1) & 0xFFFF] < 0x12:", "        elif reg['extra'][(other + 0xC) & 0xFFFF] == 0 and reg['players'][(record + 1) & 0xFFFF] <= 0x12:"),
    ("        elif reg['extra'][(other + 0xC) & 0xFFFF] == 0 and reg['players'][(record + 1) & 0xFFFF] < 0x12:", "        elif reg['extra'][(other + 0xC) & 0xFFFF] == 0 and reg['players'][(record + 1) & 0xFFFF] < 0x11:"),
    ('        other = (u16(ds, EXTRA) + (tw(i) * 0xF & 0xFFFF)) & 0xFFFF', '        other = (u16(ds, EXTRA) + (tw(i) * 0x10 & 0xFFFF)) & 0xFFFF'),
    ('def player(word):                                                            # the offset of the 8-byte record of the player `word`\n        return (u16(ds, PLAYERS) + (word * 8 & 0xFFFF)) & 0xFFFF', 'def player(word):                                                            # the offset of the 8-byte record of the player `word`\n        return (u16(ds, PLAYERS) + (word * 7 & 0xFFFF)) & 0xFFFF'),
    ("calls.append(('1B55:6557', tw(i)))", "calls.append(('1B55:6557', i))"),
    ("limit = ds[(0xA262 + (reg['teams'][(team + 0x37) & 0xFFFF] - 256 * (reg['teams'][(team + 0x37) & 0xFFFF] > 127))) & 0xFFFF]", "limit = ds[(0xA262 + reg['teams'][(team + 0x37) & 0xFFFF]) & 0xFFFF]"),
    ('    nonzero = [tw(i) for i in range(1, 0x15) if tw(i)]', '    nonzero = [tw(i) for i in range(1, 0x14) if tw(i)]'),
    ('    nonzero = [tw(i) for i in range(1, 0x15) if tw(i)]', '    nonzero = [tw(i) for i in range(2, 0x15) if tw(i)]'),
    ('        put_tw(i, nonzero[i - 1] if i <= len(nonzero) else 0)', '        put_tw(i, nonzero[-i] if i <= len(nonzero) else 0)'),
    ('nonzero[i - 1] if i <= len(nonzero) else 0', 'nonzero[i - 1] if i < len(nonzero) else 0'),
    ('    for i in range(1, 0x15):\n        put_tw(', '    for i in range(1, 0x14):\n        put_tw('),
]


def _mutant_cap(old_limit):
    """The address-space cap for one mutant: 6 GiB above what the process already maps (the tests before it in a CI chunk
    can leave it large), never above the limits already set (the #733 pattern)."""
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
    signal.signal(signal.SIGALRM, _timeout)
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (_mutant_cap(old_limit), old_limit[1]))      # a looping mutant fails with MemoryError, not an OOM kill
    signal.alarm(40)                        # a wrong reading of the quicksort's scans may never end: that too is a rule found wrong
    try:
        found = check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []
    except (MutantTimeout, MemoryError):
        found = True
    finally:
        signal.alarm(0)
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
