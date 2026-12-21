"""T332 (F327): the match end `0AB9:E008`: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t332_check", ROOT / "runs/T332/check.py")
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
    assert check.build_state(check.call('E008', (), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('TEAMS, RES, CAL = 0xD7C2, 0xD7CE, 0xD7CA', 'TEAMS, RES, CAL = 0xD7CE, 0xD7C2, 0xD7CA'),
    ('TEAMS, RES, CAL = 0xD7C2, 0xD7CE, 0xD7CA', 'TEAMS, RES, CAL = 0xD7C2, 0xD7CE, 0xD7CE'),
    ('    for team in (0, 1):', '    for team in (0,):'),
    ('u16(ds, 0xD6E4 + 2 * team)', 'u16(ds, 0xD6E5 + 2 * team)'),
    ('(u16(ds, 0xD6E4 + 2 * team) * 0x3E & 0xFFFF) - 0x3E', '(u16(ds, 0xD6E4 + 2 * team) * 0x3E & 0xFFFF)'),
    ('        for i in range(1, 12):', '        for i in range(1, 11):'),
    ('        for i in range(1, 12):', '        for i in range(0, 11):'),
    ("u16(reg['teams'], record + 2 * i - 2)", "u16(reg['teams'], record + 2 * i)"),
    ("    for near in ('0AB9:7D86', '0AB9:7D53', '0AB9:7DD3', '232A:022E'):", "    for near in ('0AB9:7D53', '0AB9:7D86', '0AB9:7DD3', '232A:022E'):"),
    ('        ds[0xD086], ds[0xD087] = ds[0xD0C5], ds[0xD0C4]', '        ds[0xD086], ds[0xD087] = ds[0xD0C4], ds[0xD0C5]'),
    ('(club * 0x3A & 0xFFFF) + week - 0x3B', '(club * 0x3A & 0xFFFF) + week - 0x3A'),
    ('(c * 0xAE & 0xFFFF) + (week * 3 & 0xFFFF) - 0xAF', '(c * 0xAE & 0xFFFF) + (week * 3 & 0xFFFF) - 0xB0'),
    ('    if ds[0xD2A] and answer_d904(stub, answer, club, week):', '    if answer_d904(stub, answer, club, week):'),
    ('    if ds[0xD2A] and answer_d904(stub, answer, club, week):', '    if ds[0xD074] and answer_d904(stub, answer, club, week):'),
    ("        stub('0AB9:7E73')\n        stub('0AB9:7EBE')", "        stub('0AB9:7EBE')\n        stub('0AB9:7E73')"),
    ('        ds[0xD0B6] = 0\n', '        ds[0xD0B6] = 1\n'),
    ('            if ds[0xD0C5] > ds[0xD0C4]:', '            if ds[0xD0C5] >= ds[0xD0C4]:'),
    ('            if ds[0xD0C5] > ds[0xD0C4]:', '            if ds[0xD0C4] > ds[0xD0C5]:'),
    ('                target = venue_at(club)\n', "                target = venue_at(reg['cal'][(venue_at(club) - 1) & 0xFFFF])\n"),
    ('(venue_at(club) - 1) & 0xFFFF', '(venue_at(club) + 1) & 0xFFFF'),
    ("reg['cal'][target] = (reg['cal'][target] & 0xF) + 0x80 & 0xFF", "reg['cal'][target] = (reg['cal'][target] & 0xF) + 0x40 & 0xFF"),
    ("reg['cal'][target] = (reg['cal'][target] & 0xF) + 0x80 & 0xFF", "reg['cal'][target] = (reg['cal'][target] & 0xF0) + 0x80 & 0xFF"),
    ("reg['cal'][target] = (reg['cal'][target] & 0xF) + 0x80 & 0xFF", "reg['cal'][target] = 0x80"),
    ("        stub('232A:022E')\n    if not ds[0xD074]:", '    if not ds[0xD074]:'),
    ('    if not ds[0xD074]:\n        if ds[0xD0C5] != ds[0xD0C4]:', '    if ds[0xD074]:\n        if ds[0xD0C5] != ds[0xD0C4]:'),
    ("        if ds[0xD0C5] != ds[0xD0C4]:\n            stub('0AB9:7CD4')", "        if ds[0xD0C5] == ds[0xD0C4]:\n            stub('0AB9:7CD4')"),
    ("        stub('0AB9:7D53')\n        stub('0AB9:B42E')\n        ds[0xDD56] = 1", "        stub('0AB9:B42E')\n        stub('0AB9:7D53')\n        ds[0xDD56] = 1"),
    ('        ds[0xDD56] = 1', '        ds[0xDD56] = 0'),
    ("stub('232A:052F', DS_SEG, 0x4B12, DS_SEG, 0xDD58)", "stub('232A:052F', DS_SEG, 0x4B13, DS_SEG, 0xDD58)"),
    ("stub('232A:052F', DS_SEG, 0x4B12, DS_SEG, 0xDD58)", "stub('232A:052F', DS_SEG, 0x4B12, DS_SEG, 0xDD5C)"),
    ("            ds[0xDE88] = answer('232A:099B', 1) & 0xFF", "            ds[0xDE88] = answer('232A:099B', 0) & 0xFF"),
    ("            action = answer('26C9:1986') & 0xFF", "            action = answer('26C9:1986')"),
    ("            if action == 0x50:\n                stub('0AB9:0577')", "            if action == 0x4F:\n                stub('0AB9:0577')"),
    ("            elif action == 0x20:\n                stub('0AB9:0B53')", "            elif action == 0x21:\n                stub('0AB9:0B53')"),
    ("            elif action == 2:\n                stub('0AB9:D5D6', 1)", "            elif action == 3:\n                stub('0AB9:D5D6', 1)"),
    ("stub('0AB9:D5D6', 1)", "stub('0AB9:D5D6', 0)"),
    ('            else:\n                break', '            elif action == 0:\n                break'),
    ("    return answer('0AB9:D904') & 0xFF", "    return answer('0AB9:D904')"),
    ("    stub('0AB9:D904', club, week)", "    stub('0AB9:D904', week, club)"),
    ("            ds[0xD0C4], ds[0xD0C5] = answer('0AB9:8434') & 0xFF, answer('0AB9:8434') & 0xFF", "            ds[0xD0C5], ds[0xD0C4] = answer('0AB9:8434') & 0xFF, answer('0AB9:8434') & 0xFF"),
    ("answer('0AB9:8434') & 0xFF, answer('0AB9:8434') & 0xFF", "answer('0AB9:8434'), answer('0AB9:8434') & 0xFF"),
    ('    week, club = u16(frame, FRAME + 4), u16(frame, FRAME + 6)', '    club, week = u16(frame, FRAME + 4), u16(frame, FRAME + 6)'),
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
