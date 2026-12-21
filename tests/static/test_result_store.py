"""T348 (F343): the result store `0AB9:E679`: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t348_check", ROOT / "runs/T348/check.py")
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
    assert check.build_state(check.call('E679', (), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('RES, CAL = 0xD7CE, 0xD7CA', 'RES, CAL = 0xD7CA, 0xD7CE'),
    ('LIST = 0xD4FB', 'LIST = 0xD4FC'),
    ('RES_SEG = 0x4C00', 'RES_SEG = 0x4C01'),
    ('FRAME_POINTER = 0xE000', 'FRAME_POINTER = 0xE001'),
    ('    week = u16(frame, FRAME + 6)', '    week = u16(frame, FRAME + 4)'),
    ('club = ds[(LIST + u16(frame, FRAME - 2)) & 0xFFFF]', 'club = ds[(LIST + u16(frame, FRAME - 3)) & 0xFFFF]'),
    ('(c * 0xAE & 0xFFFF) + (week * 3 & 0xFFFF) - 0xB1', '(c * 0xAE & 0xFFFF) + (week * 3 & 0xFFFF) - 0xB0'),
    ('(c * 0xAE & 0xFFFF) + (week * 3 & 0xFFFF) - 0xB1', '(c * 0xAD & 0xFFFF) + (week * 3 & 0xFFFF) - 0xB1'),
    ('(u16(ds, RES) + (c * 0x3A & 0xFFFF) + week - 0x3B) & 0xFFFF)', '(u16(ds, RES) + (c * 0x3A & 0xFFFF) + week - 0x3A) & 0xFFFF)'),
    ("stub('232A:01C5', u16(ds, 0xD086), RES_SEG", "stub('232A:01C5', u16(ds, 0xD087), RES_SEG"),
    ("        if reg['cal'][(at + 2) & 0xFFFF] >> 4 != 8:", "        if reg['cal'][(at + 2) & 0xFFFF] >> 4 != 4:"),
    ("        if reg['cal'][(at + 2) & 0xFFFF] >> 4 != 8:", "        if reg['cal'][(at + 2) & 0xFFFF] & 0xF != 8:"),
    ("= (reg['cal'][(at + 2) & 0xFFFF] & 0xF) + 0x40", "= (reg['cal'][(at + 2) & 0xFFFF] & 0xF) + 0x80"),
    ("= (reg['cal'][(at + 2) & 0xFFFF] & 0xF) + 0x40", "= (reg['cal'][(at + 2) & 0xFFFF] & 0xFF) + 0x40"),
    ('    mine = entry(club)\n    store(club)\n    played(mine)', '    mine = entry(club)\n    store(club)'),
    ("    opponent = reg['cal'][(mine + 1) & 0xFFFF]\n    played(entry(opponent))", "    opponent = reg['cal'][(mine + 1) & 0xFFFF]"),
    ("    opponent = reg['cal'][(mine + 1) & 0xFFFF]", "    opponent = reg['cal'][(mine + 2) & 0xFFFF]"),
    ("    stub('0AB9:E532', club, FRAME_POINTER)\n    stub('1998:1126', club, opponent)", "    stub('1998:1126', club, opponent)\n    stub('0AB9:E532', club, FRAME_POINTER)"),
    ("    stub('1998:1126', club, opponent)", "    stub('1998:1126', opponent, club)"),
    ('    ds[0xD086], ds[0xD087] = ds[0xD087], ds[0xD086]', '    pass'),
    ('    store(opponent)\n', '    store(club)\n'),
    ("    stub('0AB9:E532', opponent, FRAME_POINTER)", "    stub('0AB9:E532', club, FRAME_POINTER)"),
    ('    if frame[FRAME - 7]:', '    if frame[FRAME - 6]:'),
    ('        frame[FRAME - 6], frame[FRAME - 5] = 0xFF, 0xFF', '        frame[FRAME - 6], frame[FRAME - 5] = 0xFF, 0'),
    ('        frame[FRAME - 6], frame[FRAME - 5] = ds[0xD086], ds[0xD087]', '        frame[FRAME - 6], frame[FRAME - 5] = ds[0xD087], ds[0xD086]'),
    ("    stub('1998:1897', club, frame[FRAME - 5], frame[FRAME - 6])", "    stub('1998:1897', club, frame[FRAME - 6], frame[FRAME - 5])"),
    ("    stub('1998:1897', opponent, frame[FRAME - 6], frame[FRAME - 5])", "    stub('1998:1897', club, frame[FRAME - 6], frame[FRAME - 5])"),
    ("    stub('1998:1897', opponent, frame[FRAME - 6], frame[FRAME - 5])", "    stub('1998:1897', opponent, frame[FRAME - 5], frame[FRAME - 6])"),
    ("    if kind == 0:\n        stub('1B55:2301', club, week)", "    if kind == 1:\n        stub('1B55:2301', club, week)"),
    ("        stub('1B55:2301', club, week)", "        stub('1B55:2301', week, club)"),
    ("    elif kind == 6:\n        stub('1B55:1798', week)", "    elif kind == 5:\n        stub('1B55:1798', week)"),
    ("        if answer('1B55:1798') & 0xFF:", "        if answer('1B55:1798'):"),
    ("        if answer('1B55:1798') & 0xFF:", "        if not answer('1B55:1798') & 0xFF:"),
    ("            stub('1B55:24C3', club, week)", "            stub('1B55:24C3', opponent, week)"),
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
