"""T340 (F335): the small routines `1998:0100`, `0134`, `093F`, `1394`, `1B99` and `0AB9:C3C6`, `D1DD`: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t340_check", ROOT / "runs/T340/check.py")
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
    assert check.build_state(check.call('0100', (440,), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('0x1234DD // value & 0xFFFF', '0x1234DC // value & 0xFFFF'),
    ('0x1234DD // value & 0xFFFF', '0x1234DD // value'),
    ('0x1234DD // value & 0xFFFF', '0x1234DD // value & 0xFF'),
    ('        if not ds[0xA2EC]:', '        if ds[0xA2EC]:'),
    ("            stub('232A:0240')\n", "            stub('232A:022E')\n"),
    ("            calls.append(('out', 0x42, quotient & 0xFF))\n            calls.append(('out', 0x42, quotient >> 8))", "            calls.append(('out', 0x42, quotient >> 8))\n            calls.append(('out', 0x42, quotient & 0xFF))"),
    ("calls.append(('out', 0x42, quotient & 0xFF))", "calls.append(('out', 0x43, quotient & 0xFF))"),
    ('        if game(2):\n            sound(args[0])', '        if game(3):\n            sound(args[0])'),
    ("            sound(args[0])\n            stub('1998:00D6', args[1])", "            sound(args[1])\n            stub('1998:00D6', args[0])"),
    ("            stub('1998:00D6', args[1])\n            stub('232A:022E')", "            stub('232A:022E')\n            stub('1998:00D6', args[1])"),
    ("        reg['lists'][(off) & 0xFFFF], reg['lists'][(off + 1) & 0xFFFF] = ds[0xD32], ds[0xD33]", "        reg['lists'][(off) & 0xFFFF], reg['lists'][(off + 1) & 0xFFFF] = ds[0xD33], ds[0xD32]"),
    ("        if not ds[0xD074]:\n            stub('1998:087B', seg, off)", "        if ds[0xD074]:\n            stub('1998:087B', seg, off)"),
    ("            stub('1998:087B', seg, off)", "            stub('1998:087B', off, seg)"),
    ('(ds[0xD32] - 256 * (ds[0xD32] > 127)) * 0xA0 & 0xFFFF', 'ds[0xD32] * 0xA1 & 0xFFFF'),
    ('(u16(ds, BUF_A) + row + 0x90E) & 0xFFFF', '(u16(ds, BUF_A) + row + 0x90F) & 0xFFFF'),
    ('(u16(ds, BUF_B) + row + 0x90E) & 0xFFFF', '(u16(ds, BUF_B) + row + 0x90F) & 0xFFFF'),
    ("reg['bufB'][b], reg['bufB'][(b + 1) & 0xFFFF] = reg['bufA'][a], reg['bufA'][(a + 1) & 0xFFFF]", "reg['bufB'][b] = reg['bufA'][a]"),
    ('(u16(ds, BUF_A) + row + 0x90E) & 0xFFFF\n            b = (u16(ds, BUF_B)', '(u16(ds, BUF_B) + row + 0x90E) & 0xFFFF\n            b = (u16(ds, BUF_B)'),
    ('(idx * 0xF & 0xFFFF)', '(idx * 0xE & 0xFFFF)'),
    ("reg['extra'][(other + 8) & 0xFFFF] = 0", "reg['extra'][(other + 9) & 0xFFFF] = 0"),
    ("        stub('1B55:4E0C', idx)", "        stub('1B55:4E0C', idx + 1)"),
    ("value = (0x14 - (answer('1B55:4E0C') & 0xFF)) & 0xFFFF", "value = (0x15 - (answer('1B55:4E0C') & 0xFF)) & 0xFFFF"),
    ("value = (0x14 - (answer('1B55:4E0C') & 0xFF)) & 0xFFFF", "value = (0x14 - answer('1B55:4E0C')) & 0xFFFF"),
    ("reg['extra'][(other + 0xE) & 0xFFFF] = answer('232A:076D') & 0xFF", "reg['extra'][(other + 0xD) & 0xFFFF] = answer('232A:076D') & 0xFF"),
    ("reg['extra'][(other + 0xE) & 0xFFFF] = answer('232A:076D') & 0xFF", "reg['extra'][(other + 0xE) & 0xFFFF] = answer('232A:076D') & 0x7F"),
    ("        value = 1 if reg['teams'][(team(a) + 0x3A) & 0xFFFF] or reg['teams'][(team(b) + 0x3A) & 0xFFFF] else 0", "        value = 1 if reg['teams'][(team(a) + 0x3A) & 0xFFFF] and reg['teams'][(team(b) + 0x3A) & 0xFFFF] else 0"),
    ("        value = 1 if reg['teams'][(team(a) + 0x3A) & 0xFFFF] or reg['teams'][(team(b) + 0x3A) & 0xFFFF] else 0", "        value = 1 if reg['teams'][(team(a) + 0x3A) & 0xFFFF] else 0"),
    ("        value = 1 if reg['teams'][(team(a) + 0x3A) & 0xFFFF] or reg['teams'][(team(b) + 0x3A) & 0xFFFF] else 0", "        value = 1 if reg['teams'][(team(a) + 0x3B) & 0xFFFF] or reg['teams'][(team(b) + 0x3A) & 0xFFFF] else 0"),
    ('        if frame[FRAME - 0xA]:\n            frame[FRAME - 0xA] = 0', '        if frame[FRAME - 0xB]:\n            frame[FRAME - 0xA] = 0'),
    ('            frame[FRAME - 0xA] = 0\n            first', '            first'),
    ('(u16(frame, pointer) + 2 * ds[0x37E] - 2) & 0xFFFF', '(u16(frame, pointer) + 2 * ds[0x37E]) & 0xFFFF'),
    ('            first, second = entry(frame[FRAME - 9]), None', '            first, second = entry(frame[FRAME - 0xB]), None'),
    ('(FRAME + 4 * frame[FRAME - 0xB] - 0xC) & 0xFFFF', '(FRAME + 4 * frame[FRAME - 0xC] - 0xC) & 0xFFFF'),
    ('(u16(frame, pointer2) + 2 * frame[FRAME - 0xC] - 2) & 0xFFFF', '(u16(frame, pointer2) + 2 * frame[FRAME - 0xB] - 2) & 0xFFFF'),
    ('            for k in range(2):                            # `24BC:0203` swaps', '            for k in range(1):                            # `24BC:0203` swaps'),
    ("            if ds[0xD91]:\n                stub('0AB9:164F')", "            if not ds[0xD91]:\n                stub('0AB9:164F')"),
    ('                club = ds[(0xDCB9 + game(4)) & 0xFFFF]', '                club = ds[(0xDCB9 + game(3)) & 0xFFFF]'),
    ("                stub('1B55:7777', SEG['teams'], team(club), club)", "                stub('1B55:7777', SEG['teams'], team(club), club + 1)"),
    ("            if u16(reg['lists'], word_at[0]):", "            if reg['lists'][word_at[0]]:"),
    ('                frame[FRAME - 0xC] = ds[0x37E]', '                frame[FRAME - 0xC] = ds[0x37F]'),
    ('                frame[FRAME - 0xB] = frame[FRAME - 9]', '                frame[FRAME - 0xB] = frame[FRAME - 0xC]'),
    ('                frame[FRAME - 0xA] = 1', '                frame[FRAME - 0xA] = 2'),
    ("        if club == ds[0xDCBA]:\n            reg['table'][(u16(ds, GAME) + 4) & 0xFFFF] = 1", "        if club == ds[0xDCBB]:\n            reg['table'][(u16(ds, GAME) + 4) & 0xFFFF] = 1"),
    ("(u16(ds, GAME) + 4) & 0xFFFF] = 1\n            stub('0AB9:CBF0', 1)", "(u16(ds, GAME) + 4) & 0xFFFF] = 2\n            stub('0AB9:CBF0', 1)"),
    ("(u16(ds, GAME) + 4) & 0xFFFF] = 2\n            stub('0AB9:CBF0', 1)", "(u16(ds, GAME) + 4) & 0xFFFF] = 1\n            stub('0AB9:CBF0', 1)"),
    ('        club = frame[FRAME - 4]\n', '        club = frame[FRAME - 3]\n'),
    ("            stub('0AB9:AD43', SEG['teams'], team(club), 0)", "            stub('0AB9:AD43', SEG['teams'], team(club), 1)"),
    ("            stub('0AB9:AD43', SEG['teams'], team(club), 0)", "            stub('0AB9:AD43', SEG['teams'], team(club + 1), 0)"),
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
